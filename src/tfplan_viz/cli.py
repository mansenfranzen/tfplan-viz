"""CLI entry point for tfplan-viz."""

from pathlib import Path
from typing import Annotated

import typer

from tfplan_viz import __version__
from tfplan_viz.graph.dependency import build_dependency_graph
from tfplan_viz.output.html import generate_output_filename, render_html
from tfplan_viz.output.summary import (
    extract_plan_summary,
    format_json_summary,
    format_text_summary,
)
from tfplan_viz.parser import read_json_input
from tfplan_viz.parser.plan_parser import (
    PlanParseError,
    UnsupportedVersionError,
    parse_plan,
)
from tfplan_viz.parser.state_parser import (
    StateParseError,
    UnsupportedStateVersionError,
    parse_state,
)

app = typer.Typer(
    name="tfplan-viz",
    help="Terraform Plan Visualizer - CLI summary and interactive DAG visualization",
    no_args_is_help=True,
)


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        print(f"tfplan-viz, version {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool | None,
        typer.Option(
            "--version",
            "-v",
            help="Show version and exit.",
            callback=version_callback,
            is_eager=True,
        ),
    ] = None,
) -> None:
    """Terraform Plan Visualizer - CLI summary and interactive DAG visualization."""
    pass


@app.command()
def summary(
    plan_file: Annotated[
        Path,
        typer.Argument(
            help="Terraform plan JSON file (use '-' for stdin)",
        ),
    ],
    format: Annotated[
        str,
        typer.Option(
            "--format",
            "-f",
            help="Output format: text, json",
        ),
    ] = "text",
) -> None:
    """Display CLI summary of Terraform plan changes.

    Shows resources grouped by action type: create, destroy, update, replace.
    """
    try:
        # Read input from file or stdin
        content = read_json_input(None) if str(plan_file) == "-" else read_json_input(plan_file)

        # Parse the plan
        plan = parse_plan(content)

        # Extract summary
        plan_summary = extract_plan_summary(plan)

        # Check for empty plan (no changes)
        if plan_summary.total_changes == 0 and not plan_summary.no_change:
            print("No changes detected. Infrastructure is up-to-date.")
            raise typer.Exit(0)

        # Format output
        if format.lower() == "json":
            output = format_json_summary(plan_summary)
        else:
            output = format_text_summary(plan_summary)

        print(output)

    except FileNotFoundError:
        typer.echo(f"Error: Plan file not found: {plan_file}", err=True)
        raise typer.Exit(1) from None
    except ValueError as e:
        # From read_json_input when stdin is empty
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from None
    except PlanParseError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from None
    except UnsupportedVersionError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(2) from None


@app.command()
def visualize(
    plan_file: Annotated[
        Path,
        typer.Argument(
            help="Terraform plan JSON file (use '-' for stdin)",
        ),
    ],
    state_file: Annotated[
        Path | None,
        typer.Option(
            "--state",
            "-s",
            help="Terraform state file for complete dependency graph",
        ),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            help="Output HTML file path (default: auto-generated)",
        ),
    ] = None,
    layout: Annotated[
        str,
        typer.Option(
            "--layout",
            "-l",
            help="Graph layout algorithm: hierarchical, force",
        ),
    ] = "hierarchical",
    show_unchanged: Annotated[
        bool,
        typer.Option(
            "--show-unchanged",
            help="Include unchanged resources in visualization",
        ),
    ] = False,
) -> None:
    """Generate interactive HTML DAG visualization.

    Creates a self-contained HTML file with an interactive graph showing
    resource dependencies and change types.
    """
    try:
        # Read plan input
        is_stdin = str(plan_file) == "-"
        plan_content = read_json_input(None) if is_stdin else read_json_input(plan_file)

        # Parse the plan
        plan = parse_plan(plan_content)

        # Parse state file if provided
        state = None
        if state_file:
            try:
                state_content = read_json_input(state_file)
                state = parse_state(state_content)
            except FileNotFoundError:
                typer.echo(f"Warning: State file not found: {state_file}", err=True)
            except (StateParseError, UnsupportedStateVersionError) as e:
                typer.echo(f"Warning: Could not parse state file: {e}", err=True)

        # Build dependency graph
        def warn_callback(msg: str) -> None:
            typer.echo(msg, err=True)

        graph = build_dependency_graph(
            plan,
            state=state,
            include_unchanged=show_unchanged,
            warn_callback=warn_callback if not state else None,
        )

        # Determine output path
        if output is None:
            output = Path(generate_output_filename())

        # Map layout option
        layout_name = "force" if layout.lower() == "force" else "hierarchical"

        # Render HTML
        html_content = render_html(graph, plan, layout=layout_name)

        # Write output file
        try:
            output.write_text(html_content)
            typer.echo(f"Visualization saved to: {output}")
        except OSError as e:
            typer.echo(f"Error: Failed to write output file: {e}", err=True)
            raise typer.Exit(3) from None

    except FileNotFoundError:
        typer.echo(f"Error: Plan file not found: {plan_file}", err=True)
        raise typer.Exit(1) from None
    except ValueError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from None
    except PlanParseError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from None
    except UnsupportedVersionError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(2) from None


if __name__ == "__main__":
    app()
