"""Terraform state JSON parser."""

import json
from pathlib import Path

from pydantic import ValidationError

from tfplan_viz.models.state import TerraformState

SUPPORTED_STATE_VERSION = 4


class StateParseError(Exception):
    """Error parsing Terraform state JSON."""

    pass


class UnsupportedStateVersionError(Exception):
    """Unsupported Terraform state file version."""

    pass


def parse_state(content: str) -> TerraformState:
    """Parse Terraform state JSON content.

    Args:
        content: Raw JSON string from terraform state pull or tfstate file

    Returns:
        Parsed TerraformState model

    Raises:
        StateParseError: If JSON is invalid or doesn't match expected structure
        UnsupportedStateVersionError: If version is not supported
    """
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise StateParseError(f"Invalid JSON in state file: {e}") from e

    # Check version before parsing
    version = data.get("version")
    if version is None:
        raise StateParseError("Missing required field: version")

    if version != SUPPORTED_STATE_VERSION:
        raise UnsupportedStateVersionError(
            f"Unsupported state version: {version}. Supported: {SUPPORTED_STATE_VERSION}"
        )

    try:
        return TerraformState.model_validate(data)
    except ValidationError as e:
        raise StateParseError(f"Invalid state structure: {e}") from e


def parse_state_file(file_path: Path) -> TerraformState:
    """Parse Terraform state JSON from a file.

    Args:
        file_path: Path to the state JSON file

    Returns:
        Parsed TerraformState model

    Raises:
        FileNotFoundError: If file doesn't exist
        StateParseError: If JSON is invalid
        UnsupportedStateVersionError: If version is not supported
    """
    if not file_path.exists():
        raise FileNotFoundError(f"State file not found: {file_path}")

    content = file_path.read_text()
    return parse_state(content)
