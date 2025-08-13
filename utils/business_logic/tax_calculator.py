"""
Tax Calculator Module

A simple tool to calculate capital gains taxes on stock trades.
Handles buying / selling stocks, carrying losses forward and applying tax rates.

Basic usage:
    config = TaxConfig()
    calculator = TaxCalculator(config)
    transactions = [[
        {"operation": "buy", "unit-cost": 10.0, "quantity": 1000},
        {"operation": "sell", "unit-cost": 20.0, "quantity": 500}
    ]]
    results = calculator.calculate_taxes_for_all_transactions(transactions)
"""

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple
import logging


@dataclass
class TaxConfig:
    """
    Settings for tax calculations.

    Set your tax rate, minimum sale amount for taxes and field names.

    Args:
        tax_rate: Tax percentage as decimal (0.2 = 20%)
        tax_threshold: Minimum sale amount before taxes apply
        operation_key: Field name for buy/sell in your data
        unit_cost_key: Field name for price per share
        quantity_key: Field name for number of shares
    """

    tax_rate: Decimal = Decimal("0.2")
    tax_threshold: Decimal = Decimal("20000.0")
    operation_key: str = "operation"
    unit_cost_key: str = "unit-cost"
    quantity_key: str = "quantity"


class PortfolioTracker:
    """
    Keeps track of your stock purchases and sales.

    Tracks how much you paid for stocks, how many you own
    and any losses that can reduce future taxes.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        """Start fresh with no stocks or costs."""
        self.buy_cost = 0.0
        self.buy_quantity = 0.0
        self.current_inventory = 0.0
        self.transaction_loss = 0.0

    @property
    def weighted_avg_price(self) -> float:
        """Average price you paid for all your stocks."""
        return self.buy_cost / self.buy_quantity if self.buy_quantity > 0 else 0.0

    def process_buy(self, unit_cost: float, quantity: float):
        """Record buying more stocks."""
        cost = unit_cost * quantity
        self.buy_cost += cost
        self.buy_quantity += quantity
        self.current_inventory += quantity

    def process_sell(self, unit_cost: float, quantity: float) -> Tuple[float, float]:
        """
        Record selling stocks and calculate profit / loss.

        Returns:
            (total_money_received, profit_or_loss)
        """
        proceeds = quantity * unit_cost
        weighted_buy_cost = self.weighted_avg_price * quantity
        sales_profit = proceeds - weighted_buy_cost

        self.current_inventory -= quantity

        # Reset cost tracking when all stocks are sold
        if self.current_inventory == 0:
            self.buy_cost = 0.0
            self.buy_quantity = 0.0

        return proceeds, sales_profit


class TaxCalculator:
    """
    Calculates taxes on stock trades.

    Handles the main logic: no tax on purchases, tax on profitable sales
    above the threshold and carrying losses forward to offset future profits.
    """

    def __init__(self, config: TaxConfig, logger: Optional[logging.Logger] = None):
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        self.logger.debug(
            f"TaxCalculator initialized with tax_rate={config.tax_rate}, threshold={config.tax_threshold}"
        )

    def _extract_operation_data(self, obj: Dict[str, Any]) -> Tuple[str, float, float]:
        """
        Pull out the operation type, price and quantity from transaction data.

        Raises:
            KeyError: If required fields are missing
            ValueError: If price / quantity can't be converted to numbers
        """
        try:
            operation = obj[self.config.operation_key]
            if operation.lower() not in ["buy", "sell"]:
                raise ValueError(f"Invalid operation: {operation}")

            unit_cost = float(obj[self.config.unit_cost_key])
            quantity = float(obj[self.config.quantity_key])

            if unit_cost <= 0 or quantity <= 0:
                raise ValueError("Unit cost and quantity must be positive")

            self.logger.debug(
                f"Extracted: {operation} {quantity} shares at ${unit_cost}"
            )
            return operation, unit_cost, quantity

        except KeyError as e:
            self.logger.warning(f"Missing required field in transaction data: {e}")
            raise KeyError(f"Required field '{e}' not found in transaction data") from e
        except (ValueError, TypeError) as e:
            self.logger.warning(f"Invalid numeric value in transaction data: {e}")
            raise ValueError(
                f"Cannot convert unit_cost or quantity to number: {e}"
            ) from e

    def _calculate_buy_tax(self) -> Dict[str, float]:
        """Buying stocks never creates tax liability."""
        return {"tax": 0.0}

    def _calculate_sell_tax(
        self, proceeds: float, sales_profit: float, portfolio: PortfolioTracker
    ) -> Dict[str, float]:
        """
        Calculate tax on a stock sale based on sale amount and profit.

        Small sales (under threshold) aren't taxed but losses are tracked.
        Large sales are taxed after applying any previous losses.
        """
        self.logger.debug(
            f"Calculating tax on sale: proceeds=${proceeds}, profit=${sales_profit}"
        )

        if proceeds <= self.config.tax_threshold:
            return self._handle_below_threshold_sale(sales_profit, portfolio)
        else:
            return self._handle_above_threshold_sale(sales_profit, portfolio)

    def _handle_below_threshold_sale(
        self, sales_profit: float, portfolio: PortfolioTracker
    ) -> Dict[str, float]:
        """
        Handle small sales (under tax threshold).

        No tax on small sales, but track losses for future use.
        """
        if sales_profit < 0:
            portfolio.transaction_loss += sales_profit
            self.logger.debug(
                f"Added loss ${sales_profit} to carryover. Total loss: ${portfolio.transaction_loss}"
            )
        else:
            self.logger.debug(f"Small profitable sale ${sales_profit} - no tax")

        return {"tax": 0.0}

    def _handle_above_threshold_sale(
        self, sales_profit: float, portfolio: PortfolioTracker
    ) -> Dict[str, float]:
        """
        Handle large sales (above tax threshold).

        Apply any previous losses to reduce taxable profit, then calculate tax.
        """
        taxable_profit = sales_profit
        original_loss = portfolio.transaction_loss

        # Use previous losses to offset current profit
        if portfolio.transaction_loss < 0:
            taxable_profit += portfolio.transaction_loss
            portfolio.transaction_loss = min(0, taxable_profit)
            self.logger.debug(
                f"Applied ${-original_loss} loss carryover. Taxable profit now: ${taxable_profit}"
            )

        # Calculate tax on remaining profit
        if taxable_profit > 0:
            taxed_amount = (
                Decimal(str(taxable_profit)) * Decimal(str(self.config.tax_rate))
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            self.logger.debug(
                f"Tax calculated: ${taxed_amount} on profit of ${taxable_profit}"
            )

            # Clear losses if profit exceeded them
            if original_loss < 0:
                portfolio.transaction_loss = 0

            return {"tax": float(taxed_amount)}
        else:
            # All profit was offset by losses
            portfolio.transaction_loss = taxable_profit
            self.logger.debug(
                f"All profit offset by losses. Remaining loss: ${portfolio.transaction_loss}"
            )
            return {"tax": 0.0}

    def calculate_taxes_for_transaction(
        self, transaction: List[Dict[str, Any]]
    ) -> List[Dict[str, float]]:
        """
        Calculate taxes for one complete transaction (list of buy / sell operations).

        Processes each operation in order, maintaining running totals of
        stocks owned, costs and losses.

        Raises:
            KeyError: If transaction data is missing required fields
            ValueError: If prices/quantities aren't valid numbers
        """
        portfolio = PortfolioTracker()
        results = []

        self.logger.debug(f"Processing transaction with {len(transaction)} operations")

        for i, obj in enumerate(transaction):
            try:
                operation, unit_cost, quantity = self._extract_operation_data(obj)

                if "buy" in operation.lower():
                    portfolio.process_buy(unit_cost, quantity)
                    tax_result = self._calculate_buy_tax()
                    self.logger.debug(
                        f"Operation {i+1}: Buy {quantity} shares at ${unit_cost} - Tax: $0"
                    )
                else:  # sell operation
                    proceeds, sales_profit = portfolio.process_sell(unit_cost, quantity)
                    tax_result = self._calculate_sell_tax(
                        proceeds, sales_profit, portfolio
                    )
                    self.logger.debug(
                        f"Operation {i+1}: Sell {quantity} shares at ${unit_cost} - Tax: ${tax_result['tax']}"
                    )

                results.append(tax_result)

            except (KeyError, ValueError) as e:
                self.logger.warning(f"Error processing operation {i+1}: {e}")
                raise

        return results

    def calculate_taxes_for_all_transactions(
        self, data: List[List[Dict[str, Any]]]
    ) -> List[List[Dict[str, float]]]:
        """
        Calculate taxes for multiple independent transactions.

        Each transaction starts with a fresh portfolio (no shared state).

        Raises:
            KeyError: If transaction data is missing required fields
            ValueError: If prices/quantities aren't valid numbers
        """
        all_results = []

        self.logger.debug(f"Processing {len(data)} transactions")

        for i, transaction in enumerate(data):
            try:
                self.logger.debug(f"Starting transaction {i+1}")
                transaction_results = self.calculate_taxes_for_transaction(transaction)
                all_results.append(transaction_results)

                total_tax = sum(result["tax"] for result in transaction_results)
                self.logger.debug(
                    f"Transaction {i+1} complete. Total tax: ${total_tax}"
                )

            except (KeyError, ValueError) as e:
                self.logger.warning(f"Error processing transaction {i+1}: {e}")
                raise

        total_all_tax = sum(
            sum(result["tax"] for result in transaction_results)
            for transaction_results in all_results
        )
        self.logger.debug(
            f"All transactions complete. Grand total tax: ${total_all_tax}"
        )

        return all_results
