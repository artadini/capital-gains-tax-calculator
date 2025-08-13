"""
IO Handler for JSON data processing.

Reads JSON lines from files or stdin, outputs results to stdout.
Handles malformed JSON gracefully with logging.

Basic usage:
    handler = IOHandler()
    data = handler.parse_all()  # Read from stdin
    handler.print_results_to_stdout(results)  # Output results
"""

import json
import fileinput
from typing import Generator, Any, List, Dict
from utils.logger import get_logger

logger = get_logger(__name__)


class IOHandler:
    """
    Handles reading JSON input and writing formatted output.

    Reads JSON data line-by-line from files or stdin, skips bad lines
    and outputs tax calculation results as compact JSON.
    """

    def __init__(self, files: tuple = ()):
        """
        Set up the IO handler.

        Args:
            files: File paths to read from. Empty = read from stdin.
        """
        self.files = files
        logger.debug(f"IOHandler initialized with files: {files or 'stdin'}")

    def parse_lines(self) -> Generator[Any, None, None]:
        """
        Read and parse JSON objects line by line.

        Skips empty lines and invalid JSON. Logs warnings for bad data
        but keeps processing the rest.

        Yields:
            Parsed JSON objects from valid lines

        Example:
            for transaction in handler.parse_lines():
                process(transaction)
        """
        line_count = 0
        valid_count = 0

        try:
            with fileinput.input(files=self.files, encoding="utf-8") as file:
                for line in file:
                    line_count += 1
                    line = line.strip()

                    if not line:
                        logger.debug(f"Skipped empty line {line_count}")
                        continue

                    json_obj = self._parse_json_line(line, line_count)
                    if json_obj is not None:
                        valid_count += 1
                        yield json_obj

        except FileNotFoundError as e:
            logger.warning(f"File not found: {e}")
            raise FileNotFoundError(f"Cannot read input file: {e}") from e
        except PermissionError as e:
            logger.warning(f"Permission denied reading file: {e}")
            raise PermissionError(f"Cannot access input file: {e}") from e

        logger.debug(f"Parsing complete: {valid_count}/{line_count} valid lines")

    def _parse_json_line(self, line: str, line_count: int) -> Any:
        """Parse a single JSON line, returning None if invalid."""
        try:
            json_obj = json.loads(line)
            logger.debug(f"Parsed valid JSON from line {line_count}")
            return json_obj
        except json.JSONDecodeError as e:
            logger.warning(
                f"Line {line_count}: Invalid JSON at position {e.pos} - {e.msg}. "
                f"Content: {line[:50]}{'...' if len(line) > 50 else ''}"
            )
            return None

    def parse_all(self) -> List[Any]:
        """
        Get all valid JSON objects as a list.

        Convenience method that reads everything into memory at once.

        Returns:
            List of all parsed JSON objects

        Raises:
            FileNotFoundError: If input files don't exist
            PermissionError: If can't read input files
        """
        try:
            data = list(self.parse_lines())
            logger.debug(f"Loaded {len(data)} JSON objects into memory")
            return data
        except (FileNotFoundError, PermissionError):
            raise  # Re-raise file errors from parse_lines

    def print_results_to_stdout(self, results: List[List[Dict[str, float]]]) -> None:
        """
        Output tax calculation results as JSON lines.

        Prints one compact JSON line per transaction to stdout.
        Format: [{"tax":0.0},{"tax":100.0}]

        Args:
            results: Tax calculation results - list of transactions,
                    where each transaction is a list of tax dictionaries
        """
        if not results:
            logger.warning("No results to output")
            return

        logger.debug(f"Outputting {len(results)} transaction results")

        for i, transaction_result in enumerate(results):
            try:
                json_output = json.dumps(transaction_result, separators=(",", ":"))
                print(json_output)
                logger.debug(
                    f"Output transaction {i+1}: {len(transaction_result)} operations"
                )

            except (TypeError, ValueError) as e:
                logger.warning(f"Failed to serialize transaction {i+1} results: {e}")
                # Print error placeholder so output line count matches input
                print('{"error": "serialization_failed"}')

    def format_json_compact(self, data: Any) -> str:
        """
        Convert data to compact JSON string.

        Removes unnecessary whitespace for smaller output.

        Args:
            data: Any JSON-serializable data

        Returns:
            Compact JSON string

        Raises:
            TypeError: If data contains non-serializable objects
            ValueError: If data contains invalid values (like NaN)
        """
        try:
            return json.dumps(data, separators=(",", ":"))
        except (TypeError, ValueError) as e:
            logger.warning(f"JSON serialization failed: {e}")
            raise
