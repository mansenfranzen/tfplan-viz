"""Unit tests for plan parser."""

import json
from pathlib import Path

import pytest

from tfplan_viz.models.plan import ChangeAction
from tfplan_viz.parser.plan_parser import (
    PlanParseError,
    UnsupportedVersionError,
    parse_plan,
    parse_plan_file,
)

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


class TestParsePlan:
    """Tests for parse_plan function."""

    def test_parse_valid_create_plan(self) -> None:
        """Test parsing a valid plan with create actions."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)

        assert plan.format_version == "1.2"
        assert plan.terraform_version == "1.5.0"
        assert len(plan.resource_changes) == 5

        # Check first resource
        rc = plan.resource_changes[0]
        assert rc.address == "terraform_data.network"
        assert rc.type == "terraform_data"
        assert rc.name == "network"
        assert rc.change.actions == [ChangeAction.CREATE]
        assert rc.change.action_type == "create"

    def test_parse_mixed_changes_plan(self) -> None:
        """Test parsing a plan with mixed change types."""
        content = (FIXTURES_DIR / "plan-mixed.json").read_text()
        plan = parse_plan(content)

        assert len(plan.resource_changes) == 5

        # Find each type of change
        actions = {rc.address: rc.change.action_type for rc in plan.resource_changes}

        assert actions["terraform_data.network"] == "no-op"
        assert actions["terraform_data.subnet_a"] == "update"
        assert actions["terraform_data.subnet_b"] == "delete"
        assert actions["terraform_data.instance"] == "replace"
        assert actions["null_resource.new_resource"] == "create"

    def test_parse_empty_plan(self) -> None:
        """Test parsing a plan with no changes."""
        content = (FIXTURES_DIR / "plan-empty.json").read_text()
        plan = parse_plan(content)

        assert len(plan.resource_changes) == 2
        for rc in plan.resource_changes:
            assert rc.change.action_type == "no-op"

    def test_parse_invalid_json(self) -> None:
        """Test error handling for invalid JSON."""
        with pytest.raises(PlanParseError, match="Invalid JSON"):
            parse_plan("{ invalid json }")

    def test_parse_missing_format_version(self) -> None:
        """Test error handling for missing format_version."""
        content = json.dumps({"terraform_version": "1.5.0"})
        with pytest.raises(PlanParseError, match="Missing required field: format_version"):
            parse_plan(content)

    def test_parse_unsupported_version(self) -> None:
        """Test error handling for unsupported format version."""
        content = json.dumps({"format_version": "0.3", "terraform_version": "1.0.0"})
        with pytest.raises(UnsupportedVersionError, match="Unsupported plan format version: 0.3"):
            parse_plan(content)

    def test_parse_supported_versions(self) -> None:
        """Test parsing with all supported format versions."""
        for version in ["1.0", "1.1", "1.2"]:
            content = json.dumps(
                {"format_version": version, "terraform_version": "1.5.0", "resource_changes": []}
            )
            plan = parse_plan(content)
            assert plan.format_version == version

    def test_parse_with_configuration(self) -> None:
        """Test parsing plan with configuration block."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)

        assert plan.configuration is not None
        assert plan.configuration.root_module is not None
        assert len(plan.configuration.root_module.resources) == 4

        # Check depends_on parsing
        subnet_a = next(r for r in plan.configuration.root_module.resources if r.name == "subnet_a")
        assert "terraform_data.network" in subnet_a.depends_on

    def test_parse_with_module_calls(self) -> None:
        """Test parsing plan with module calls."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)

        assert plan.configuration is not None
        module_calls = plan.configuration.root_module.module_calls
        assert "database" in module_calls
        assert module_calls["database"].source == "./modules/mock-db"


class TestParsePlanFile:
    """Tests for parse_plan_file function."""

    def test_parse_existing_file(self) -> None:
        """Test parsing an existing file."""
        plan = parse_plan_file(FIXTURES_DIR / "plan-create.json")
        assert plan.format_version == "1.2"

    def test_parse_nonexistent_file(self) -> None:
        """Test error handling for nonexistent file."""
        with pytest.raises(FileNotFoundError, match="Plan file not found"):
            parse_plan_file(Path("/nonexistent/plan.json"))
