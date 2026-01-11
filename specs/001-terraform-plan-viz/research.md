# Research: Terraform Plan Visualizer

**Feature**: 001-terraform-plan-viz  
**Date**: 2026-01-11

## Executive Summary

This document captures technology decisions and research findings for building the Terraform Plan Visualizer tool.

---

## 1. Terraform Plan JSON Parsing

### Decision
Use Python stdlib `json` module with **Pydantic v2** models for type-safe parsing of Terraform plan JSON.

### Rationale
- Terraform's `terraform show -json planfile` outputs a well-documented JSON structure
- No specialized library needed—stdlib `json` handles parsing
- Pydantic provides runtime validation, auto-documentation, and IDE support
- Pydantic v2 offers significant performance improvements over v1

### Terraform Plan JSON Structure (v1.5+)

Key paths for extracting visualization data:

| Data Needed | JSON Path | Notes |
|-------------|-----------|-------|
| Resources with changes | `resource_changes[]` | Primary source for change actions |
| Change actions | `resource_changes[].change.actions` | `["create"]`, `["update"]`, `["delete"]`, `["create", "delete"]` (replace) |
| Before/after values | `resource_changes[].change.before/after` | For showing attribute changes |
| Dependency expressions | `configuration.root_module.resources[].expressions` | Implicit dependencies |
| Explicit depends_on | `configuration.root_module.resources[].depends_on` | Explicit dependencies |
| Module relationships | `configuration.root_module.module_calls` | For module-level dependencies |
| Format version | `format_version` | Validate compatibility (expect "1.0", "1.1", "1.2") |

### Alternatives Considered

| Option | Verdict | Reason |
|--------|---------|--------|
| `python-terraform` | ❌ Rejected | Wrapper for CLI execution, doesn't parse JSON |
| `pyhcl2` | ❌ Rejected | Parses HCL source files, not plan JSON output |
| Plain dict access | ⚠️ Considered | Works but error-prone, no validation |
| dataclasses | ⚠️ Considered | Less powerful validation than Pydantic |
| **Pydantic v2** | ✅ Selected | Type safety, validation, performance |

---

## 2. Terraform State File Parsing

### Decision
Parse state JSON directly using stdlib `json` with Pydantic models. Extract dependencies from `resources[].instances[].dependencies` array.

### Rationale
- State files have a simpler structure than plan files
- Dependencies are pre-resolved by Terraform (no expression parsing needed)
- Same Pydantic approach ensures consistency with plan parsing

### State File Structure (`terraform.tfstate` / `terraform state pull`)

```
{
  "version": 4,
  "terraform_version": "1.5.0",
  "resources": [
    {
      "mode": "managed",
      "type": "aws_instance",
      "name": "example",
      "instances": [
        {
          "attributes": { "id": "i-123", ... },
          "dependencies": ["aws_subnet.main", "aws_vpc.primary"]
        }
      ]
    }
  ]
}
```

### Plan vs State for Dependencies

| Source | Dependency Data | Best For |
|--------|-----------------|----------|
| Plan JSON `configuration` block | Expressions + depends_on | Pre-apply visualization |
| State JSON `instances[].dependencies` | Resolved dependencies | Post-apply / complete graph |

### Recommendation
- When state file provided: Use `dependencies` array (complete, resolved)
- Plan-only mode: Parse `depends_on` and attempt expression analysis with warning

---

## 3. Interactive HTML DAG Visualization

### Decision
Use **Cytoscape.js** with **dagre** layout extension for hierarchical DAG rendering, embedded directly in HTML output.

### Rationale
1. `cytoscape-dagre` provides proper directed graph hierarchical layout
2. Rich styling API for create/update/delete color coding
3. Built-in selection, hover tooltips, filtering
4. Can be fully embedded (no CDN required)
5. Excellent performance with 500+ nodes

### Library Comparison

| Feature | vis.js Network | D3.js | Cytoscape.js |
|---------|---------------|-------|--------------|
| Hierarchical layout | ✅ Built-in | ⚠️ Manual | ✅ dagre extension |
| Force-directed | ✅ Built-in | ✅ Excellent | ✅ CoSE, CoSE-Bilkent |
| Pan/zoom | ✅ Built-in | ⚠️ Manual impl | ✅ Built-in |
| Self-contained bundle | ✅ ~500KB | ✅ ~280KB | ✅ ~400KB + layouts |
| 500 nodes performance | ✅ Good | ⚠️ Varies | ✅ Excellent |
| DAG-specific features | ⚠️ Basic | ⚠️ Manual | ✅ Purpose-built |
| Learning curve | Low | High | Medium |

### Self-Contained Embedding Strategy

```python
# Build time: Download and bundle JS libraries
# Runtime: Embed minified JS directly in HTML template

html_output = f"""
<!DOCTYPE html>
<html>
<head>
  <style>{embedded_css}</style>
  <script>{cytoscape_min_js}</script>
  <script>{dagre_min_js}</script>
  <script>{cytoscape_dagre_min_js}</script>
</head>
<body>
  <div id="cy"></div>
  <script>
    const graphData = {json.dumps(graph_data)};
    // Initialize cytoscape with embedded data
  </script>
</body>
</html>
"""
```

### Alternatives Considered

| Library | Verdict | Reason |
|---------|---------|--------|
| **vis.js** | ⚠️ Backup | Simpler API, good hierarchical, less DAG-specific |
| **D3.js** | ❌ Rejected | Too low-level, requires significant custom code |
| **Mermaid.js** | ❌ Rejected | Limited interactivity, static rendering focus |
| **GoJS** | ❌ Rejected | Commercial license required |
| **Sigma.js** | ❌ Rejected | Large graph focus, no hierarchical layout |

---

## 4. Python CLI Framework

### Decision
Use **Typer** for CLI implementation.

### Rationale
- Type hints-based API reduces boilerplate
- Automatic `--help` generation from docstrings and type annotations
- Built-in shell completion
- `CliRunner` for testing (inherited from Click)
- Modern Python feel

### CLI Design

```python
import typer
from pathlib import Path
from typing import Optional
import sys

app = typer.Typer(help="Terraform Plan Visualizer")

@app.command()
def summary(
    plan_file: Path = typer.Argument(..., help="Terraform plan JSON file"),
    format: str = typer.Option("text", "--format", "-f", help="Output format: text, json"),
):
    """Display CLI summary of Terraform plan changes."""
    pass

@app.command()
def visualize(
    plan_file: Path = typer.Argument(..., help="Terraform plan JSON file"),
    state_file: Optional[Path] = typer.Option(None, "--state", "-s", help="Terraform state file"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output HTML file"),
    layout: str = typer.Option("hierarchical", "--layout", "-l", help="Layout: hierarchical, force"),
):
    """Generate interactive HTML DAG visualization."""
    pass
```

### stdin Support Pattern

```python
def read_json_input(file_path: Optional[Path]) -> dict:
    """Read JSON from file or stdin."""
    if file_path is None or str(file_path) == "-":
        if sys.stdin.isatty():
            raise typer.BadParameter("No input. Provide file path or pipe JSON to stdin.")
        return json.load(sys.stdin)
    return json.loads(file_path.read_text())
```

### Alternatives Considered

| Library | Verdict | Reason |
|---------|---------|--------|
| **argparse** | ⚠️ Considered | Stdlib but verbose, no type hints |
| **Click** | ⚠️ Considered | Excellent, Typer builds on it |
| **Fire** | ❌ Rejected | Too magic-heavy, less control |

---

## 5. Local Terraform Development Setup

### Decision
Use `terraform_data`, `null_resource`, and `local_file` providers to create realistic test fixtures without cloud dependencies.

### Rationale
- No cloud credentials or costs required
- Deterministic, reproducible test data
- Generates valid plan and state JSON structures
- Can simulate all change scenarios (create, update, delete, replace)

### Test Terraform Configuration

```hcl
# tests/fixtures/terraform/main.tf

terraform {
  required_version = ">= 1.5.0"
}

# Simulates base infrastructure (VPC-like)
resource "terraform_data" "network" {
  input = "vpc-main"
}

# Dependent resources (subnet-like)
resource "terraform_data" "subnet_a" {
  input = "subnet-a"
  depends_on = [terraform_data.network]
}

resource "terraform_data" "subnet_b" {
  input = "subnet-b"
  depends_on = [terraform_data.network]
}

# Resource with implicit dependency via expression
resource "terraform_data" "instance" {
  input = jsonencode({
    subnet = terraform_data.subnet_a.output
    name   = "web-server"
  })
}

# Module dependency
module "database" {
  source = "./modules/mock-db"
  vpc_id = terraform_data.network.output
}

# Null resource for variety
resource "null_resource" "provisioner" {
  triggers = {
    instance_id = terraform_data.instance.id
  }
}
```

### Test Scenarios

| Scenario | How to Generate |
|----------|-----------------|
| Create operations | `terraform plan` on fresh state |
| Update operations | Change `input` values, then plan |
| Delete operations | Remove resources from config, plan |
| Replace operations | Change `triggers` in null_resource |
| Module dependencies | Module outputs referenced by root |
| No changes | `terraform plan` after `apply` |

### Generating Test Fixtures

```bash
cd tests/fixtures/terraform/
terraform init
terraform plan -out=tfplan
terraform show -json tfplan > ../plan.json
terraform apply -auto-approve
terraform state pull > ../state.json
```

---

## Summary of Technology Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Language | Python | 3.11+ |
| CLI Framework | Typer | 0.9+ |
| Data Models | Pydantic | 2.0+ |
| Testing | pytest | 7.0+ |
| Visualization | Cytoscape.js + dagre | Embedded |
| Test Infrastructure | terraform_data, null_resource | TF 1.5+ |
| Package Management | uv | Latest |

### Python Dependencies (`pyproject.toml`)

```toml
[project]
name = "tfplan-viz"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "typer>=0.9.0",
    "pydantic>=2.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-cov>=4.0.0",
    "mypy>=1.0.0",
    "ruff>=0.1.0",
]

[project.scripts]
tfplan-viz = "tfplan_viz.cli:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

### Package Management with uv

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create venv and install
uv venv
uv pip install -e ".[dev]"

# Add a new dependency
uv pip install <package>

# Sync dependencies from pyproject.toml
uv pip install -e ".[dev]"
```
