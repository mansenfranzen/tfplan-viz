"""Contract tests for HTML visualization output."""

import json
import re
import tempfile
from pathlib import Path

import pytest

from tfplan_viz.graph.dependency import build_dependency_graph
from tfplan_viz.output.html import generate_output_filename, render_html
from tfplan_viz.parser.plan_parser import parse_plan
from tfplan_viz.parser.state_parser import parse_state

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


class TestHtmlStructure:
    """Tests for HTML output structure."""

    def test_html_is_valid_document(self) -> None:
        """Test HTML has proper document structure."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "<!DOCTYPE html>" in html
        assert "<html" in html
        assert "</html>" in html
        assert "<head>" in html
        assert "</head>" in html
        assert "<body>" in html
        assert "</body>" in html

    def test_html_has_embedded_css(self) -> None:
        """Test HTML has embedded CSS styles."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "<style>" in html
        assert "</style>" in html
        # Check for key CSS classes
        assert "#cy" in html
        assert ".sidebar" in html

    def test_html_has_embedded_javascript(self) -> None:
        """Test HTML has embedded JavaScript libraries."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "<script>" in html
        # Check for Cytoscape.js
        assert "cytoscape" in html.lower()

    def test_html_is_self_contained(self) -> None:
        """Test HTML has no external dependencies (CDN links)."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        # Should not contain CDN links
        assert "cdn." not in html.lower()
        assert "unpkg.com" not in html
        assert "cdnjs.cloudflare.com" not in html

    def test_html_has_graph_container(self) -> None:
        """Test HTML has Cytoscape container element."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert 'id="cy"' in html


class TestHtmlGraphData:
    """Tests for embedded graph data in HTML."""

    def test_html_contains_graph_data(self) -> None:
        """Test HTML contains embedded graph data."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "elements" in html
        # Check for node addresses
        assert "terraform_data.network" in html

    def test_html_contains_metadata(self) -> None:
        """Test HTML contains metadata."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "terraform_version" in html
        assert "1.5.0" in html
        assert "generated_at" in html


class TestHtmlNodeColors:
    """Tests for node color coding in HTML."""

    def test_create_nodes_are_green(self) -> None:
        """Test create action nodes have green color."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        # Green color for create
        assert "#4CAF50" in html

    def test_mixed_plan_has_all_colors(self) -> None:
        """Test mixed plan has all action colors."""
        content = (FIXTURES_DIR / "plan-mixed.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan, include_unchanged=True)
        html = render_html(graph, plan)

        # Create (green)
        assert "#4CAF50" in html
        # Update (yellow)
        assert "#FFC107" in html
        # Delete (red)
        assert "#f44336" in html
        # Replace (orange)
        assert "#FF9800" in html


class TestHtmlInteractivity:
    """Tests for HTML interactive features."""

    def test_html_has_filter_buttons(self) -> None:
        """Test HTML has filter toggle buttons."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "filter-btn" in html
        assert "Create" in html
        assert "Update" in html
        assert "Delete" in html

    def test_html_has_search_input(self) -> None:
        """Test HTML has search functionality."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "search-input" in html
        assert "Search resources" in html

    def test_html_has_layout_toggle(self) -> None:
        """Test HTML has layout switching."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "layout-select" in html
        assert "Hierarchical" in html
        assert "Force-Directed" in html

    def test_html_has_details_panel(self) -> None:
        """Test HTML has resource details panel."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        assert "resource-details" in html
        assert "Resource Details" in html


class TestOutputFilename:
    """Tests for auto-generated filename."""

    def test_filename_format(self) -> None:
        """Test auto-generated filename format."""
        filename = generate_output_filename()

        # Format: plan-YYYY-MM-DD-HHMMSS.html
        assert filename.startswith("plan-")
        assert filename.endswith(".html")
        assert re.match(r"plan-\d{4}-\d{2}-\d{2}-\d{6}\.html", filename)


class TestLayoutOptions:
    """Tests for layout options."""

    def test_hierarchical_layout_default(self) -> None:
        """Test hierarchical layout is default."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan)

        # Dagre is the hierarchical layout
        assert "dagre" in html.lower()

    def test_force_layout_option(self) -> None:
        """Test force-directed layout option."""
        content = (FIXTURES_DIR / "plan-create.json").read_text()
        plan = parse_plan(content)
        graph = build_dependency_graph(plan)
        html = render_html(graph, plan, layout="force")

        # CoSE is the force-directed layout
        assert "cose" in html.lower()
