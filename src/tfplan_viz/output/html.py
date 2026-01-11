"""HTML visualization output generator."""

import json
from datetime import datetime
from pathlib import Path

from tfplan_viz.graph.dependency import DependencyGraph
from tfplan_viz.models.plan import TerraformPlan

# Path to assets directory
ASSETS_DIR = Path(__file__).parent.parent / "assets"


def get_embedded_js() -> str:
    """Read and concatenate all embedded JavaScript libraries."""
    js_files = [
        "cytoscape.min.js",
        "dagre.min.js",
        "cytoscape-dagre.min.js",
    ]

    js_content = []
    for filename in js_files:
        js_path = ASSETS_DIR / filename
        if js_path.exists():
            js_content.append(js_path.read_text())

    return "\n".join(js_content)


def get_html_template() -> str:
    """Read the HTML template."""
    template_path = ASSETS_DIR / "template.html"
    return template_path.read_text()


def render_html(
    graph: DependencyGraph,
    plan: TerraformPlan,
    layout: str = "hierarchical",
) -> str:
    """Render the dependency graph as a self-contained HTML file.

    Args:
        graph: DependencyGraph to visualize
        plan: Original TerraformPlan for metadata
        layout: Layout algorithm ('hierarchical' or 'force')

    Returns:
        Complete HTML string
    """
    # Get template
    template = get_html_template()

    # Get embedded JS libraries
    embedded_js = get_embedded_js()

    # Prepare graph data
    graph_data = graph.to_cytoscape_elements()

    # Prepare metadata
    metadata = {
        "generated_at": datetime.now().isoformat(),
        "terraform_version": plan.terraform_version,
        "format_version": plan.format_version,
        "total_resources": len(graph.nodes),
        "has_circular_deps": graph.has_circular_deps,
        "change_counts": _count_changes(graph),
        "layout": layout,
    }

    # Replace placeholders in template
    html = template.replace("<!-- JS_PLACEHOLDER -->", f"<script>{embedded_js}</script>")
    html = html.replace("/* GRAPH_DATA_PLACEHOLDER */ {}", json.dumps(graph_data))
    html = html.replace("/* METADATA_PLACEHOLDER */ {}", json.dumps(metadata))

    # Set initial layout based on option
    if layout == "force":
        html = html.replace(
            '<option value="dagre">Hierarchical (Dagre)</option>',
            '<option value="dagre">Hierarchical (Dagre)</option>',
        )
        html = html.replace(
            '<option value="cose">Force-Directed (CoSE)</option>',
            '<option value="cose" selected>Force-Directed (CoSE)</option>',
        )
        # Update initial layout in JavaScript
        html = html.replace("name: 'dagre',", "name: 'cose',")

    return html


def _count_changes(graph: DependencyGraph) -> dict[str, int]:
    """Count resources by change type."""
    counts: dict[str, int] = {
        "create": 0,
        "update": 0,
        "delete": 0,
        "replace": 0,
        "no-op": 0,
    }

    for node in graph.nodes:
        if node.action in counts:
            counts[node.action] += 1

    return counts


def generate_output_filename() -> str:
    """Generate an auto-named output filename with timestamp.

    Returns:
        Filename in format plan-YYYY-MM-DD-HHMMSS.html
    """
    now = datetime.now()
    return f"plan-{now.strftime('%Y-%m-%d-%H%M%S')}.html"
