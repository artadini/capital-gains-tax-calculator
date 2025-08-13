import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pytest
from utils.business_logic.tax_calculator import TaxCalculator, TaxConfig


@pytest.fixture
def sample_transaction_data():
    """Fixture providing sample transaction data for testing."""
    return [
        [
            {"operation": "buy", "unit-cost": 10.0, "quantity": 1000},
            {"operation": "sell", "unit-cost": 15.0, "quantity": 500},
        ],
        [
            {"operation": "buy", "unit-cost": 20.0, "quantity": 500},
            {"operation": "sell", "unit-cost": 25.0, "quantity": 250},
        ],
    ]


class TestTaxCalculatorIntegration:
    """Integration tests for the complete tax calculation system."""

    def test_with_fixture_sample_data(self, sample_transaction_data):
        """Use shared fixture sample data."""
        config = TaxConfig()
        calculator = TaxCalculator(config)
        results = calculator.calculate_taxes_for_all_transactions(
            sample_transaction_data
        )

        assert len(results) == 2
        assert results[0][0]["tax"] == 0.0
        assert results[0][1]["tax"] == 0.0
        assert results[1][1]["tax"] == 0.0

    def test_simple_buy_sell_scenario(self):
        config = TaxConfig()
        calculator = TaxCalculator(config)
        data = [
            [
                {"operation": "buy", "unit-cost": 10.00, "quantity": 10000},
                {"operation": "sell", "unit-cost": 20.00, "quantity": 5000},
            ]
        ]
        results = calculator.calculate_taxes_for_all_transactions(data)
        expected = [[{"tax": 0.0}, {"tax": 10000.0}]]
        assert results == expected

    def test_multiple_buys_single_sell(self):
        config = TaxConfig()
        calculator = TaxCalculator(config)
        data = [
            [
                {"operation": "buy", "unit-cost": 10.0, "quantity": 1000},
                {"operation": "buy", "unit-cost": 20.0, "quantity": 1000},
                {"operation": "sell", "unit-cost": 25.0, "quantity": 1000},
            ]
        ]
        results = calculator.calculate_taxes_for_all_transactions(data)
        expected = [[{"tax": 0.0}, {"tax": 0.0}, {"tax": 2000.0}]]
        assert results == expected

    def test_loss_carryover_scenario(self):
        config = TaxConfig()
        calculator = TaxCalculator(config)
        data = [
            [
                {"operation": "buy", "unit-cost": 20.0, "quantity": 10000},
                {"operation": "sell", "unit-cost": 25.0, "quantity": 5000},
                {"operation": "sell", "unit-cost": 10.0, "quantity": 5000},
            ]
        ]
        results = calculator.calculate_taxes_for_all_transactions(data)
        expected = [[{"tax": 0.0}, {"tax": 5000.0}, {"tax": 0.0}]]
        assert results == expected

    def test_below_threshold_sales(self):
        config = TaxConfig(tax_threshold=1000.0)
        calculator = TaxCalculator(config)
        data = [
            [
                {"operation": "buy", "unit-cost": 10.0, "quantity": 50},
                {"operation": "sell", "unit-cost": 15.0, "quantity": 50},
            ]
        ]
        results = calculator.calculate_taxes_for_all_transactions(data)
        expected = [[{"tax": 0.0}, {"tax": 0.0}]]
        assert results == expected

    def test_complete_inventory_clearance(self):
        config = TaxConfig()
        calculator = TaxCalculator(config)
        data = [
            [
                {"operation": "buy", "unit-cost": 10.0, "quantity": 1000},
                {"operation": "sell", "unit-cost": 20.0, "quantity": 1000},
                {"operation": "buy", "unit-cost": 15.0, "quantity": 500},
                {"operation": "sell", "unit-cost": 25.0, "quantity": 500},
            ]
        ]
        results = calculator.calculate_taxes_for_all_transactions(data)
        expected = [[{"tax": 0.0}, {"tax": 0.0}, {"tax": 0.0}, {"tax": 0.0}]]
        assert results == expected

    def test_custom_configuration(self):
        config = TaxConfig(tax_rate=0.15, tax_threshold=15000.0)
        calculator = TaxCalculator(config)
        data = [
            [
                {"operation": "buy", "unit-cost": 10.0, "quantity": 1000},
                {"operation": "sell", "unit-cost": 25.0, "quantity": 1000},
            ]
        ]
        results = calculator.calculate_taxes_for_all_transactions(data)
        expected = [[{"tax": 0.0}, {"tax": 2250.0}]]
        assert results == expected
