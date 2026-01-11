"""Integration tests for the summary CLI command."""

import json
from pathlib import Path

from typer.testing import CliRunner

from tfplan_viz.cli import app

runner = CliRunner()

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


class TestSummaryCommand:
    """Tests for the summary command."""

    def test_summary_create_plan_text(self) -> None:
        """Test summary command with create plan, text output."""
        result = runner.invoke(app, ["summary", str(FIXTURES_DIR / "plan-create.json")])

        assert result.exit_code == 0
        assert "✅ Create (5):" in result.stdout
        assert "+ terraform_data.network" in result.stdout
        assert "+ terraform_data.subnet_a" in result.stdout
        assert "Total: 5 change(s)" in result.stdout

    def test_summary_mixed_plan_text(self) -> None:
        """Test summary command with mixed changes, text output."""
        result = runner.invoke(app, ["summary", str(FIXTURES_DIR / "plan-mixed.json")])

        assert result.exit_code == 0
        assert "✅ Create (1):" in result.stdout
        assert "❌ Destroy (1):" in result.stdout
        assert "🔄 Update (1):" in result.stdout
        assert "♻️  Replace (1):" in result.stdout
        assert "Total: 4 change(s)" in result.stdout

    def test_summary_empty_plan(self) -> None:
        """Test summary command with empty plan (no changes)."""
        result = runner.invoke(app, ["summary", str(FIXTURES_DIR / "plan-empty.json")])

        assert result.exit_code == 0
        assert "No changes detected" in result.stdout

    def test_summary_json_format(self) -> None:
        """Test summary command with JSON output format."""
        result = runner.invoke(
            app, ["summary", str(FIXTURES_DIR / "plan-mixed.json"), "--format", "json"]
        )

        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["create"] == ["null_resource.new_resource"]
        assert data["delete"] == ["terraform_data.subnet_b"]
        assert data["update"] == ["terraform_data.subnet_a"]
        assert data["replace"] == ["terraform_data.instance"]
        assert data["total_changes"] == 4

    def test_summary_json_format_short_option(self) -> None:
        """Test summary command with JSON output format using short option."""
        result = runner.invoke(
            app, ["summary", str(FIXTURES_DIR / "plan-create.json"), "-f", "json"]
        )

        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert len(data["create"]) == 5
        assert data["total_changes"] == 5

    def test_summary_file_not_found(self) -> None:
        """Test error handling for nonexistent file."""
        result = runner.invoke(app, ["summary", "/nonexistent/plan.json"])

        assert result.exit_code == 1
        output = result.stdout + (result.stderr or "")
        assert "Error:" in output or "not found" in output.lower()

    def test_summary_invalid_json(self) -> None:
        """Test error handling for invalid JSON."""
        # Create a temp file with invalid JSON
        import tempfile

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{ invalid json }")
            temp_path = f.name

        try:
            result = runner.invoke(app, ["summary", temp_path])
            assert result.exit_code == 1
            output = result.stdout + (result.stderr or "")
            assert "Invalid JSON" in output
        finally:
            Path(temp_path).unlink()

    def test_summary_unsupported_version(self) -> None:
        """Test error handling for unsupported format version."""
        import tempfile

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"format_version": "0.3", "terraform_version": "1.0.0"}, f)
            temp_path = f.name

        try:
            result = runner.invoke(app, ["summary", temp_path])
            assert result.exit_code == 2
            output = result.stdout + (result.stderr or "")
            assert "Unsupported" in output
        finally:
            Path(temp_path).unlink()

    def test_summary_stdin_input(self) -> None:
        """Test summary command with stdin input."""
        plan_content = (FIXTURES_DIR / "plan-create.json").read_text()
        result = runner.invoke(app, ["summary", "-"], input=plan_content)

        assert result.exit_code == 0
        assert "✅ Create (5):" in result.stdout


class TestHelpCommand:
    """Tests for help output."""

    def test_main_help(self) -> None:
        """Test main help output."""
        result = runner.invoke(app, ["--help"])

        assert result.exit_code == 0
        assert "summary" in result.stdout
        assert "Terraform Plan Visualizer" in result.stdout

    def test_summary_help(self) -> None:
        """Test summary command help."""
        result = runner.invoke(app, ["summary", "--help"])

        assert result.exit_code == 0
        assert "PLAN_FILE" in result.stdout
        assert "--format" in result.stdout


class TestVersionCommand:
    """Tests for version output."""

    def test_version_flag(self) -> None:
        """Test --version flag."""
        result = runner.invoke(app, ["--version"])

        assert result.exit_code == 0
        assert "tfplan-viz, version" in result.stdout
