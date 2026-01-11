"""Terraform plan JSON parser."""

import json
from pathlib import Path

from pydantic import ValidationError

from tfplan_viz.models.plan import TerraformPlan

SUPPORTED_FORMAT_VERSIONS = {"1.0", "1.1", "1.2"}


class PlanParseError(Exception):
    """Error parsing Terraform plan JSON."""

    pass


class UnsupportedVersionError(Exception):
    """Unsupported Terraform plan format version."""

    pass


def parse_plan(content: str) -> TerraformPlan:
    """Parse Terraform plan JSON content.

    Args:
        content: Raw JSON string from terraform show -json

    Returns:
        Parsed TerraformPlan model

    Raises:
        PlanParseError: If JSON is invalid or doesn't match expected structure
        UnsupportedVersionError: If format_version is not supported
    """
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise PlanParseError(f"Invalid JSON in plan file: {e}") from e

    # Check format version before parsing
    format_version = data.get("format_version")
    if format_version is None:
        raise PlanParseError("Missing required field: format_version")

    if format_version not in SUPPORTED_FORMAT_VERSIONS:
        raise UnsupportedVersionError(
            f"Unsupported plan format version: {format_version}. "
            f"Supported versions: {', '.join(sorted(SUPPORTED_FORMAT_VERSIONS))}"
        )

    try:
        return TerraformPlan.model_validate(data)
    except ValidationError as e:
        raise PlanParseError(f"Invalid plan structure: {e}") from e


def parse_plan_file(file_path: Path) -> TerraformPlan:
    """Parse Terraform plan JSON from a file.

    Args:
        file_path: Path to the plan JSON file

    Returns:
        Parsed TerraformPlan model

    Raises:
        FileNotFoundError: If file doesn't exist
        PlanParseError: If JSON is invalid
        UnsupportedVersionError: If format_version is not supported
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Plan file not found: {file_path}")

    content = file_path.read_text()
    return parse_plan(content)
