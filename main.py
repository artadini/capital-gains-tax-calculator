from utils.io.io_handler import IOHandler
from utils.logger import get_logger
from utils.business_logic.tax_calculator import TaxCalculator, TaxConfig


def main():
    """Main function to orchestrate the tax calculation process."""
    logger = get_logger(__name__)

    # Parse input data
    parser = IOHandler(files=())
    parsed_data = parser.parse_all()

    # Initialize tax calculator with configuration
    config = TaxConfig()
    calculator = TaxCalculator(config, logger)

    # Calculate taxes for all transactions
    results = calculator.calculate_taxes_for_all_transactions(parsed_data)

    # Print results to stdout
    parser.print_results_to_stdout(results)

    return results


if __name__ == "__main__":
    main()
