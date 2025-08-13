import pytest
import json
from unittest.mock import patch
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from utils.io.io_handler import IOHandler


def test_print_results_to_stdout_valid_results(capsys):
    """Test printing valid tax calculation results to stdout."""
    handler = IOHandler()

    # Sample tax calculation results
    results = [
        [{"tax": 0.0}, {"tax": 100.0}],  # Transaction 1: 2 operations
        [{"tax": 50.0}],  # Transaction 2: 1 operation
        [{"tax": 0.0}, {"tax": 25.5}, {"tax": 75.25}],  # Transaction 3: 3 operations
    ]

    handler.print_results_to_stdout(results)

    # Capture stdout output
    captured = capsys.readouterr()
    output_lines = captured.out.strip().split("\n")

    # Verify correct number of lines
    assert len(output_lines) == 3

    # Verify each line is valid compact JSON
    expected_outputs = [
        '[{"tax":0.0},{"tax":100.0}]',
        '[{"tax":50.0}]',
        '[{"tax":0.0},{"tax":25.5},{"tax":75.25}]',
    ]

    for i, line in enumerate(output_lines):
        assert line == expected_outputs[i]
        # Verify it's valid JSON
        parsed = json.loads(line)
        assert isinstance(parsed, list)


def test_print_results_to_stdout_empty_results(capsys, caplog):
    """Test handling of empty results list."""
    handler = IOHandler()

    handler.print_results_to_stdout([])

    # Should print nothing to stdout
    captured = capsys.readouterr()
    assert captured.out == ""

    # Should log a warning
    assert "No results to output" in caplog.text


def test_print_results_to_stdout_single_transaction(capsys):
    """Test printing a single transaction with multiple operations."""
    handler = IOHandler()

    results = [[{"tax": 0.0}, {"tax": 150.75}, {"tax": 0.0}, {"tax": 200.0}]]

    handler.print_results_to_stdout(results)

    captured = capsys.readouterr()
    output_lines = captured.out.strip().split("\n")

    assert len(output_lines) == 1
    assert output_lines[0] == '[{"tax":0.0},{"tax":150.75},{"tax":0.0},{"tax":200.0}]'


def test_print_results_to_stdout_empty_transactions(capsys):
    """Test printing transactions that contain empty operation lists."""
    handler = IOHandler()

    results = [
        [],  # Empty transaction
        [{"tax": 100.0}],  # Normal transaction
        [],  # Another empty transaction
    ]

    handler.print_results_to_stdout(results)

    captured = capsys.readouterr()
    output_lines = captured.out.strip().split("\n")

    assert len(output_lines) == 3
    assert output_lines[0] == "[]"
    assert output_lines[1] == '[{"tax":100.0}]'
    assert output_lines[2] == "[]"


@patch("utils.io.io_handler.logger")
def test_print_results_to_stdout_logging(mock_logger, capsys):
    """Test that appropriate debug logs are generated."""
    handler = IOHandler()

    results = [[{"tax": 0.0}, {"tax": 100.0}], [{"tax": 50.0}]]

    handler.print_results_to_stdout(results)

    # Verify debug logging calls
    mock_logger.debug.assert_any_call("Outputting 2 transaction results")
    mock_logger.debug.assert_any_call("Output transaction 1: 2 operations")
    mock_logger.debug.assert_any_call("Output transaction 2: 1 operations")


def test_print_results_to_stdout_complex_data_types(capsys):
    """Test printing results with various numeric types."""
    handler = IOHandler()

    results = [
        [
            {"tax": 0},  # int
            {"tax": 100.0},  # float
            {"tax": 25.5},  # float with decimal
            {"tax": 0.0},  # float zero
        ]
    ]

    handler.print_results_to_stdout(results)

    captured = capsys.readouterr()
    output_lines = captured.out.strip().split("\n")

    assert len(output_lines) == 1
    assert output_lines[0] == '[{"tax":0},{"tax":100.0},{"tax":25.5},{"tax":0.0}]'

    # Verify the output is valid JSON and can be parsed back
    parsed = json.loads(output_lines[0])
    assert len(parsed) == 4
    assert parsed[0]["tax"] == 0
    assert parsed[1]["tax"] == 100.0
    assert parsed[2]["tax"] == 25.5
    assert parsed[3]["tax"] == 0.0


if __name__ == "__main__":
    pytest.main([__file__])
