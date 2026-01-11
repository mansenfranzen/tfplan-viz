"""Integration tests for the visualize CLI command."""

import tempfile
from pathlib import Path

from typer.testing import CliRunner

from tfplan_viz.cli import app

runner = CliRunner()

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


class TestVisualizeCommand:
    """Tests for the visualize command."""

    def test_visualize_creates_html_file(self) -> None:
        """Test visualize command creates an HTML file."""
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            output_path = f.name

        try:
            result = runner.invoke(
                app,
                ["visualize", str(FIXTURES_DIR / "plan-create.json"), "-o", output_path],
            )

            assert result.exit_code == 0
            assert Path(output_path).exists()
            assert "Visualization saved to:" in result.stdout

            # Verify HTML content
            content = Path(output_path).read_text()
            assert "<!DOCTYPE html>" in content
            assert "cytoscape" in content.lower()
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_visualize_with_state_file(self) -> None:
        """Test visualize command with state file."""
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            output_path = f.name

        try:
            result = runner.invoke(
                app,
                [
                    "visualize",
                    str(FIXTURES_DIR / "plan-create.json"),
                    "--state",
                    str(FIXTURES_DIR / "state.json"),
                    "-o",
                    output_path,
                ],
            )

            assert result.exit_code == 0
            assert Path(output_path).exists()
            # Should not show warning about missing state
            assert "No state file provided" not in result.stdout
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_visualize_without_state_shows_warning(self) -> None:
        """Test visualize without state file shows warning."""
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            output_path = f.name

        try:
            result = runner.invoke(
                app,
                ["visualize", str(FIXTURES_DIR / "plan-create.json"), "-o", output_path],
            )

            assert result.exit_code == 0
            # Warning goes to stderr
            output = result.stdout + (result.stderr or "")
            assert "No state file provided" in output or "Warning" in output
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_visualize_auto_generated_filename(self) -> None:
        """Test visualize with auto-generated filename."""
        result = runner.invoke(
            app,
            ["visualize", str(FIXTURES_DIR / "plan-create.json")],
        )

        assert result.exit_code == 0
        assert "Visualization saved to: plan-" in result.stdout
        assert ".html" in result.stdout

        # Extract filename and clean up
        import re

        match = re.search(r"plan-[\d-]+\.html", result.stdout)
        if match:
            filename = match.group()
            Path(filename).unlink(missing_ok=True)

    def test_visualize_force_layout(self) -> None:
        """Test visualize with force-directed layout."""
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            output_path = f.name

        try:
            result = runner.invoke(
                app,
                [
                    "visualize",
                    str(FIXTURES_DIR / "plan-create.json"),
                    "--layout",
                    "force",
                    "-o",
                    output_path,
                ],
            )

            assert result.exit_code == 0

            content = Path(output_path).read_text()
            assert "cose" in content  # CoSE is the force-directed layout
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_visualize_show_unchanged(self) -> None:
        """Test visualize with --show-unchanged flag."""
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            output_path = f.name

        try:
            result = runner.invoke(
                app,
                [
                    "visualize",
                    str(FIXTURES_DIR / "plan-mixed.json"),
                    "--show-unchanged",
                    "-o",
                    output_path,
                ],
            )

            assert result.exit_code == 0

            content = Path(output_path).read_text()
            # Should include the no-op resource
            assert "terraform_data.network" in content
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_visualize_file_not_found(self) -> None:
        """Test error handling for nonexistent file."""
        result = runner.invoke(app, ["visualize", "/nonexistent/plan.json"])

        assert result.exit_code == 1
        output = result.stdout + (result.stderr or "")
        assert "Error:" in output or "not found" in output.lower()

    def test_visualize_invalid_json(self) -> None:
        """Test error handling for invalid JSON."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{ invalid json }")
            temp_path = f.name

        try:
            result = runner.invoke(app, ["visualize", temp_path])
            assert result.exit_code == 1
            output = result.stdout + (result.stderr or "")
            assert "Invalid JSON" in output
        finally:
            Path(temp_path).unlink()

    def test_visualize_stdin_input(self) -> None:
        """Test visualize command with stdin input."""
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            output_path = f.name

        plan_content = (FIXTURES_DIR / "plan-create.json").read_text()

        try:
            result = runner.invoke(
                app,
                ["visualize", "-", "-o", output_path],
                input=plan_content,
            )

            assert result.exit_code == 0
            assert Path(output_path).exists()
        finally:
            Path(output_path).unlink(missing_ok=True)


class TestVisualizeHelp:
    """Tests for visualize help output."""

    def test_visualize_help(self) -> None:
        """Test visualize command help."""
        result = runner.invoke(app, ["visualize", "--help"])

        assert result.exit_code == 0
        assert "PLAN_FILE" in result.stdout
        assert "--state" in result.stdout
        assert "--output" in result.stdout
        assert "--layout" in result.stdout
        assert "--show-unchanged" in result.stdout
