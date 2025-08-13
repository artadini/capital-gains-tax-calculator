import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from unittest.mock import Mock, patch


class TestMainFunction:
    """Integration tests for the main function."""

    @patch("utils.business_logic.tax_calculator.TaxCalculator")
    @patch("utils.io.io_handler.IOHandler")
    @patch("utils.logger.get_logger")
    def test_main_function_integration(
        self, mock_get_logger, mock_io_handler, mock_tax_calculator
    ):
        """Test the main function with mocked dependencies."""
        from main import main

        # Setup mocks
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger

        mock_parser = Mock()
        mock_parsed_data = [[{"operation": "buy", "unit-cost": 10.0, "quantity": 100}]]
        mock_parser.parse_all.return_value = mock_parsed_data
        mock_io_handler.return_value = mock_parser

        mock_calculator_instance = Mock()
        mock_results = [[{"tax": 0.0}]]
        mock_calculator_instance.calculate_taxes_for_all_transactions.return_value = (
            mock_results
        )
        mock_tax_calculator.return_value = mock_calculator_instance

        # Execute main function
        results = main()

        # Verify interactions
        mock_io_handler.assert_called_once_with(files=())
        mock_parser.parse_all.assert_called_once()
        mock_tax_calculator.assert_called_once()
        mock_calculator_instance.calculate_taxes_for_all_transactions.assert_called_once_with(
            mock_parsed_data
        )

        assert results == mock_results
