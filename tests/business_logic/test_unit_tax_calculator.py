import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from decimal import Decimal, ROUND_HALF_UP
import pytest
from unittest.mock import Mock
from utils.business_logic.tax_calculator import (
    TaxConfig,
    PortfolioTracker,
    TaxCalculator,
)


# ------------------------
# Fixtures
# ------------------------


@pytest.fixture
def config():
    """Fixture providing a default TaxConfig."""
    return TaxConfig()


@pytest.fixture
def calculator(config):
    """Fixture providing a TaxCalculator with a mocked logger."""
    mock_logger = Mock()
    return TaxCalculator(config, mock_logger)


# ------------------------
# TaxConfig Tests
# ------------------------


class TestTaxConfig:
    """Unit tests for TaxConfig configuration."""

    def test_default_config_values(self, config):
        rounded_rate = config.tax_rate.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        rounded_expected = Decimal("0.2").quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        assert rounded_rate == rounded_expected
        assert config.operation_key == "operation"
        assert config.unit_cost_key == "unit-cost"
        assert config.quantity_key == "quantity"

    def test_custom_config_values(self):
        custom = TaxConfig(
            tax_rate=0.15,
            tax_threshold=15000.0,
            operation_key="op",
            unit_cost_key="cost",
            quantity_key="qty",
        )
        assert custom.tax_rate == 0.15
        assert custom.tax_threshold == 15000.0
        assert custom.operation_key == "op"
        assert custom.unit_cost_key == "cost"
        assert custom.quantity_key == "qty"


# ------------------------
# PortfolioTracker Tests
# ------------------------


class TestPortfolioTracker:
    """Unit tests for inventory tracking and price calculation."""

    def test_initial_state(self):
        tracker = PortfolioTracker()
        assert tracker.buy_cost == 0.0
        assert tracker.buy_quantity == 0.0
        assert tracker.current_inventory == 0.0
        assert tracker.transaction_loss == 0.0
        assert tracker.weighted_avg_price == 0.0

    def test_reset(self):
        tracker = PortfolioTracker()
        tracker.buy_cost = 100.0
        tracker.buy_quantity = 10.0
        tracker.current_inventory = 5.0
        tracker.transaction_loss = -50.0
        tracker.reset()
        assert tracker.buy_cost == 0.0
        assert tracker.buy_quantity == 0.0
        assert tracker.current_inventory == 0.0
        assert tracker.transaction_loss == 0.0

    def test_weighted_avg_price_calculation(self):
        tracker = PortfolioTracker()
        tracker.buy_cost = 1000.0
        tracker.buy_quantity = 100.0
        assert tracker.weighted_avg_price == 10.0

    def test_weighted_avg_price_zero_quantity(self):
        tracker = PortfolioTracker()
        tracker.buy_cost = 1000.0
        tracker.buy_quantity = 0.0
        assert tracker.weighted_avg_price == 0.0

    def test_process_buy_single_purchase(self):
        tracker = PortfolioTracker()
        tracker.process_buy(10.0, 100.0)
        assert tracker.buy_cost == 1000.0
        assert tracker.buy_quantity == 100.0
        assert tracker.current_inventory == 100.0
        assert tracker.weighted_avg_price == 10.0

    def test_process_buy_multiple_purchases(self):
        tracker = PortfolioTracker()
        tracker.process_buy(10.0, 100.0)
        tracker.process_buy(20.0, 50.0)
        assert tracker.buy_cost == 2000.0
        assert tracker.buy_quantity == 150.0
        assert tracker.current_inventory == 150.0
        assert abs(tracker.weighted_avg_price - 13.333333333333334) < 1e-10

    def test_process_sell_partial(self):
        tracker = PortfolioTracker()
        tracker.process_buy(10.0, 100.0)
        proceeds, profit = tracker.process_sell(15.0, 50.0)
        assert proceeds == 750.0
        assert profit == 250.0
        assert tracker.current_inventory == 50.0

    def test_process_sell_complete(self):
        tracker = PortfolioTracker()
        tracker.process_buy(10.0, 100.0)
        proceeds, profit = tracker.process_sell(15.0, 100.0)
        assert proceeds == 1500.0
        assert profit == 500.0
        assert tracker.current_inventory == 0.0
        assert tracker.buy_cost == 0.0
        assert tracker.buy_quantity == 0.0

    def test_process_sell_loss(self):
        tracker = PortfolioTracker()
        tracker.process_buy(20.0, 100.0)
        proceeds, profit = tracker.process_sell(15.0, 50.0)
        assert proceeds == 750.0
        assert profit == -250.0
        assert tracker.current_inventory == 50.0


# ------------------------
# TaxCalculator Tests
# ------------------------


class TestTaxCalculator:
    """Unit tests for the core tax calculation engine."""

    def test_extract_operation_data(self, calculator):
        obj = {"operation": "buy", "unit-cost": 10.50, "quantity": 100}
        operation, unit_cost, quantity = calculator._extract_operation_data(obj)
        assert operation == "buy"
        assert unit_cost == 10.50
        assert quantity == 100.0

    def test_extract_operation_data_string_numbers(self, calculator):
        obj = {"operation": "sell", "unit-cost": "15.75", "quantity": "200"}
        operation, unit_cost, quantity = calculator._extract_operation_data(obj)
        assert operation == "sell"
        assert unit_cost == 15.75
        assert quantity == 200.0

    def test_calculate_buy_tax(self, calculator):
        assert calculator._calculate_buy_tax() == {"tax": 0.0}

    def test_handle_below_threshold_sale_profit(self, calculator):
        portfolio = PortfolioTracker()
        result = calculator._handle_below_threshold_sale(100.0, portfolio)
        assert result == {"tax": 0.0}
        assert portfolio.transaction_loss == 0.0

    def test_handle_below_threshold_sale_loss(self, calculator):
        portfolio = PortfolioTracker()
        result = calculator._handle_below_threshold_sale(-100.0, portfolio)
        assert result == {"tax": 0.0}
        assert portfolio.transaction_loss == -100.0

    def test_handle_above_threshold_sale_profit_no_loss_carryover(self, calculator):
        portfolio = PortfolioTracker()
        result = calculator._handle_above_threshold_sale(1000.0, portfolio)
        assert result == {"tax": 200.0}
        assert portfolio.transaction_loss == 0.0

    def test_handle_above_threshold_sale_profit_with_loss_carryover_partial(
        self, calculator
    ):
        portfolio = PortfolioTracker()
        portfolio.transaction_loss = -500.0
        result = calculator._handle_above_threshold_sale(1000.0, portfolio)
        assert result == {"tax": 100.0}
        assert portfolio.transaction_loss == 0.0

    def test_handle_above_threshold_sale_profit_with_loss_carryover_complete(
        self, calculator
    ):
        portfolio = PortfolioTracker()
        portfolio.transaction_loss = -1500.0
        result = calculator._handle_above_threshold_sale(1000.0, portfolio)
        assert result == {"tax": 0.0}
        assert portfolio.transaction_loss == -500.0

    def test_handle_above_threshold_sale_loss(self, calculator):
        portfolio = PortfolioTracker()
        result = calculator._handle_above_threshold_sale(-200.0, portfolio)
        assert result == {"tax": 0.0}
        assert portfolio.transaction_loss == -200.0

    def test_calculate_taxes_for_transaction_buy_only(self, calculator):
        transaction = [
            {"operation": "buy", "unit-cost": 10.0, "quantity": 100},
            {"operation": "buy", "unit-cost": 15.0, "quantity": 50},
        ]
        results = calculator.calculate_taxes_for_transaction(transaction)
        assert results == [{"tax": 0.0}, {"tax": 0.0}]

    def test_calculate_taxes_for_transaction_buy_and_sell(self, calculator):
        transaction = [
            {"operation": "buy", "unit-cost": 10.0, "quantity": 1000},
            {"operation": "sell", "unit-cost": 25.0, "quantity": 500},
        ]
        results = calculator.calculate_taxes_for_transaction(transaction)
        assert results == [{"tax": 0.0}, {"tax": 0.0}]

    def test_calculate_taxes_for_all_transactions(self, calculator):
        data = [
            [{"operation": "buy", "unit-cost": 10.0, "quantity": 100}],
            [{"operation": "sell", "unit-cost": 15.0, "quantity": 50}],
        ]
        results = calculator.calculate_taxes_for_all_transactions(data)
        assert len(results) == 2
        assert results[0] == [{"tax": 0.0}]
        assert results[1] == [{"tax": 0.0}]
