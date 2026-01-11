"""Unit tests for state parser."""

import json
from pathlib import Path

import pytest

from tfplan_viz.models.plan import ResourceMode
from tfplan_viz.parser.state_parser import (
    StateParseError,
    UnsupportedStateVersionError,
    parse_state,
    parse_state_file,
)

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


class TestParseState:
    """Tests for parse_state function."""

    def test_parse_valid_state(self) -> None:
        """Test parsing a valid state file."""
        content = (FIXTURES_DIR / "state.json").read_text()
        state = parse_state(content)

        assert state.version == 4
        assert state.terraform_version == "1.5.0"
        assert state.serial == 5
        assert state.lineage == "abc123-def456-ghi789"
        assert len(state.resources) == 6

    def test_parse_resource_properties(self) -> None:
        """Test parsing resource properties."""
        content = (FIXTURES_DIR / "state.json").read_text()
        state = parse_state(content)

        network = next(r for r in state.resources if r.name == "network")
        assert network.type == "terraform_data"
        assert network.mode == ResourceMode.MANAGED
        assert network.address == "terraform_data.network"
        assert len(network.instances) == 1
        assert network.instances[0].attributes["id"] == "abc123"

    def test_parse_resource_dependencies(self) -> None:
        """Test parsing resource dependencies from state."""
        content = (FIXTURES_DIR / "state.json").read_text()
        state = parse_state(content)

        subnet_a = next(r for r in state.resources if r.name == "subnet_a")
        assert "terraform_data.network" in subnet_a.instances[0].dependencies

        instance = next(r for r in state.resources if r.name == "instance" and r.module is None)
        assert "terraform_data.network" in instance.instances[0].dependencies
        assert "terraform_data.subnet_a" in instance.instances[0].dependencies

    def test_parse_module_resources(self) -> None:
        """Test parsing resources in modules."""
        content = (FIXTURES_DIR / "state.json").read_text()
        state = parse_state(content)

        db_instance = next(
            r for r in state.resources if r.name == "db_instance" and r.module == "module.database"
        )
        assert db_instance.address == "module.database.terraform_data.db_instance"

    def test_parse_invalid_json(self) -> None:
        """Test error handling for invalid JSON."""
        with pytest.raises(StateParseError, match="Invalid JSON"):
            parse_state("{ invalid json }")

    def test_parse_missing_version(self) -> None:
        """Test error handling for missing version."""
        content = json.dumps({"terraform_version": "1.5.0", "serial": 1, "lineage": "test"})
        with pytest.raises(StateParseError, match="Missing required field: version"):
            parse_state(content)

    def test_parse_unsupported_version(self) -> None:
        """Test error handling for unsupported state version."""
        content = json.dumps(
            {"version": 3, "terraform_version": "1.0.0", "serial": 1, "lineage": "test"}
        )
        with pytest.raises(UnsupportedStateVersionError, match="Unsupported state version: 3"):
            parse_state(content)

    def test_parse_supported_version(self) -> None:
        """Test parsing with supported version."""
        content = json.dumps(
            {
                "version": 4,
                "terraform_version": "1.5.0",
                "serial": 1,
                "lineage": "test",
                "resources": [],
            }
        )
        state = parse_state(content)
        assert state.version == 4


class TestParseStateFile:
    """Tests for parse_state_file function."""

    def test_parse_existing_file(self) -> None:
        """Test parsing an existing file."""
        state = parse_state_file(FIXTURES_DIR / "state.json")
        assert state.version == 4

    def test_parse_nonexistent_file(self) -> None:
        """Test error handling for nonexistent file."""
        with pytest.raises(FileNotFoundError, match="State file not found"):
            parse_state_file(Path("/nonexistent/state.json"))
