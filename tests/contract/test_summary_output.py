"""Contract tests for summary output format."""

import json
from pathlib import Path

import pytest

from tfplan_viz.output.summary import PlanSummary, extract_plan_summary
from tfplan_viz.parser.plan_parser import parse_plan

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


class TestSummaryTextContract:
    """Tests for text summary output format contract."""

    def test_create_section_format(self) -> None:
        """Test create section uses correct emoji and format."""
        summary = PlanSummary(create=["aws_instance.web", "aws_subnet.main"])
        text = summary.to_text()

        assert "✅ Create (2):" in text
        assert "  + aws_instance.web" in text
        assert "  + aws_subnet.main" in text

    def test_delete_section_format(self) -> None:
        """Test delete section uses correct emoji and format."""
        summary = PlanSummary(delete=["aws_instance.old"])
        text = summary.to_text()

        assert "❌ Destroy (1):" in text
        assert "  - aws_instance.old" in text

    def test_update_section_format(self) -> None:
        """Test update section uses correct emoji and format."""
        summary = PlanSummary(update=["aws_security_group.default"])
        text = summary.to_text()

        assert "🔄 Update (1):" in text
        assert "  ~ aws_security_group.default" in text

    def test_replace_section_format(self) -> None:
        """Test replace section uses correct emoji and format."""
        summary = PlanSummary(replace=["null_resource.provisioner"])
        text = summary.to_text()

        assert "♻️  Replace (1):" in text
        assert "  -/+ null_resource.provisioner" in text

    def test_total_changes_format(self) -> None:
        """Test total changes line format."""
        summary = PlanSummary(
            create=["a.b", "c.d"],
            delete=["e.f"],
            update=["g.h"],
            replace=["i.j"],
        )
        text = summary.to_text()

        assert "Total: 5 change(s)" in text

    def test_empty_plan_message(self) -> None:
        """Test empty plan produces correct message."""
        summary = PlanSummary()
        text = summary.to_text()

        assert text == "No changes detected. Infrastructure is up-to-date."

    def test_resources_are_sorted(self) -> None:
        """Test resources are sorted alphabetically within each section."""
        summary = PlanSummary(create=["z_resource.last", "a_resource.first", "m_resource.middle"])
        text = summary.to_text()

        # Check order in text
        first_pos = text.find("a_resource.first")
        middle_pos = text.find("m_resource.middle")
        last_pos = text.find("z_resource.last")

        assert first_pos < middle_pos < last_pos


class TestSummaryJsonContract:
    """Tests for JSON summary output format contract."""

    def test_json_structure(self) -> None:
        """Test JSON output has required fields."""
        summary = PlanSummary(
            create=["a.b"],
            delete=["c.d"],
            update=["e.f"],
            replace=["g.h"],
        )
        data = summary.to_json()

        assert "create" in data
        assert "delete" in data
        assert "update" in data
        assert "replace" in data
        assert "total_changes" in data

    def test_json_arrays_are_lists(self) -> None:
        """Test JSON arrays are actually lists."""
        summary = PlanSummary(create=["a.b"])
        data = summary.to_json()

        assert isinstance(data["create"], list)
        assert isinstance(data["delete"], list)
        assert isinstance(data["update"], list)
        assert isinstance(data["replace"], list)

    def test_json_total_changes_is_int(self) -> None:
        """Test total_changes is an integer."""
        summary = PlanSummary(create=["a.b", "c.d"])
        data = summary.to_json()

        assert isinstance(data["total_changes"], int)
        assert data["total_changes"] == 2

    def test_json_resources_are_sorted(self) -> None:
        """Test resources are sorted in JSON output."""
        summary = PlanSummary(create=["z.last", "a.first", "m.middle"])
        data = summary.to_json()

        assert data["create"] == ["a.first", "m.middle", "z.last"]

    def test_json_is_valid_json_string(self) -> None:
        """Test to_json_string produces valid JSON."""
        summary = PlanSummary(create=["a.b"])
        json_str = summary.to_json_string()

        # Should not raise
        parsed = json.loads(json_str)
        assert parsed["create"] == ["a.b"]

    def test_json_matches_cli_contract(self) -> None:
        """Test JSON output matches CLI contract specification."""
        # Per contracts/cli.md, JSON output should have this structure
        content = (FIXTURES_DIR / "plan-mixed.json").read_text()
        plan = parse_plan(content)
        summary = extract_plan_summary(plan)
        data = summary.to_json()

        # Verify structure matches contract
        expected_keys = {"create", "delete", "update", "replace", "total_changes"}
        assert set(data.keys()) == expected_keys

        # Verify types
        for key in ["create", "delete", "update", "replace"]:
            assert isinstance(data[key], list)
            for item in data[key]:
                assert isinstance(item, str)

        assert isinstance(data["total_changes"], int)


class TestExtractPlanSummary:
    """Tests for extract_plan_summary function."""

    def test_extract_from_create_plan(self) -> None:
        """Test extracting summary from create-only plan."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        summary = extract_plan_summary(plan)

        assert len(summary.create) == 5
        assert len(summary.delete) == 0
        assert len(summary.update) == 0
        assert len(summary.replace) == 0

    def test_extract_from_mixed_plan(self) -> None:
        """Test extracting summary from mixed changes plan."""
        content = (FIXTURES_DIR / "plan-mixed.json").read_text()
        plan = parse_plan(content)
        summary = extract_plan_summary(plan)

        assert len(summary.create) == 1
        assert len(summary.delete) == 1
        assert len(summary.update) == 1
        assert len(summary.replace) == 1
        assert len(summary.no_change) == 1

    def test_extract_from_empty_plan(self) -> None:
        """Test extracting summary from no-changes plan."""
        content = (FIXTURES_DIR / "plan-empty.json").read_text()
        plan = parse_plan(content)
        summary = extract_plan_summary(plan)

        assert summary.total_changes == 0
        assert len(summary.no_change) == 2
