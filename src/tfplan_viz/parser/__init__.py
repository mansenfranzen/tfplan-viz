"""Terraform plan and state JSON parsers."""

import sys
from pathlib import Path


def read_json_input(file_path: Path | None) -> str:
    """Read JSON content from file or stdin.

    Args:
        file_path: Path to JSON file, or None/"-" for stdin

    Returns:
        Raw JSON string content

    Raises:
        ValueError: If stdin requested but terminal is interactive
        FileNotFoundError: If file doesn't exist
    """
    if file_path is None or str(file_path) == "-":
        if sys.stdin.isatty():
            raise ValueError("No input. Provide file path or pipe JSON to stdin.")
        return sys.stdin.read()

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    return file_path.read_text()
