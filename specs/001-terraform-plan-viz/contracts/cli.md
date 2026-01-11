# CLI Interface Contract: tfplan-viz

**Feature**: 001-terraform-plan-viz  
**Version**: 1.0.0

## Overview

This document defines the command-line interface contract for the `tfplan-viz` tool.

---

## Installation

```bash
pip install tfplan-viz
```

---

## Commands

### `tfplan-viz summary`

Display a CLI summary of Terraform plan changes.

#### Usage

```bash
tfplan-viz summary <PLAN_FILE> [OPTIONS]
```

#### Arguments

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| `PLAN_FILE` | PATH | Yes | Path to Terraform plan JSON file |

#### Options

| Option | Short | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `--format` | `-f` | `text\|json` | `text` | Output format |
| `--help` | | | | Show help message |

#### Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | Invalid input file |
| 2 | Unsupported plan format version |

#### Example Output (text)

```
✅ Create (3):
  + aws_instance.web
  + aws_security_group.web
  + aws_subnet.main

❌ Destroy (1):
  - aws_instance.old_server

🔄 Update (2):
  ~ aws_security_group.default
  ~ aws_route_table.main

♻️  Replace (1):
  -/+ null_resource.provisioner

Total: 7 change(s)
```

#### Example Output (json)

```json
{
  "create": [
    "aws_instance.web",
    "aws_security_group.web",
    "aws_subnet.main"
  ],
  "delete": [
    "aws_instance.old_server"
  ],
  "update": [
    "aws_security_group.default",
    "aws_route_table.main"
  ],
  "replace": [
    "null_resource.provisioner"
  ],
  "total_changes": 7
}
```

---

### `tfplan-viz visualize`

Generate an interactive HTML DAG visualization.

#### Usage

```bash
tfplan-viz visualize <PLAN_FILE> [OPTIONS]
```

#### Arguments

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| `PLAN_FILE` | PATH | Yes | Path to Terraform plan JSON file |

#### Options

| Option | Short | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `--state` | `-s` | PATH | None | Terraform state file for complete dependency graph |
| `--output` | `-o` | PATH | Auto-generated | Output HTML file path |
| `--layout` | `-l` | `hierarchical\|force` | `hierarchical` | Graph layout algorithm |
| `--show-unchanged` | | FLAG | False | Include unchanged resources |
| `--help` | | | | Show help message |

#### Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | Invalid input file |
| 2 | Unsupported plan format version |
| 3 | Failed to write output file |

#### Auto-generated Filename

When `--output` is not specified:
```
plan-YYYY-MM-DD-HHMMSS.html
```

Example: `plan-2026-01-11-143022.html`

#### Example

```bash
# Basic usage
tfplan-viz visualize plan.json

# With state file for complete dependencies
tfplan-viz visualize plan.json --state terraform.tfstate

# Custom output and layout
tfplan-viz visualize plan.json -o infrastructure.html -l force

# Include unchanged resources
tfplan-viz visualize plan.json --show-unchanged
```

---

### `tfplan-viz --version`

Display version information.

```bash
tfplan-viz --version
# Output: tfplan-viz, version 0.1.0
```

---

### `tfplan-viz --help`

Display help for all commands.

```bash
tfplan-viz --help
```

Output:
```
Usage: tfplan-viz [OPTIONS] COMMAND [ARGS]...

  Terraform Plan Visualizer - CLI summary and interactive DAG visualization

Options:
  --version  Show version and exit.
  --help     Show this message and exit.

Commands:
  summary    Display CLI summary of Terraform plan changes.
  visualize  Generate interactive HTML DAG visualization.
```

---

## stdin Support

Both commands support reading from stdin using `-` as the file argument:

```bash
# Pipe plan JSON directly
terraform show -json tfplan | tfplan-viz summary -

# Use with process substitution
tfplan-viz visualize <(terraform show -json tfplan)
```

---

## Error Messages

### Invalid JSON

```
Error: Invalid JSON in plan file: Expecting property name enclosed in double quotes at line 42
```

### Unsupported Format Version

```
Error: Unsupported plan format version: 0.3. Supported versions: 1.0, 1.1, 1.2
```

### File Not Found

```
Error: Plan file not found: /path/to/plan.json
```

### Empty Plan

```
No changes detected. Infrastructure is up-to-date.
```

---

## Generated HTML Structure

The visualization output is a self-contained HTML file with:

1. **Embedded JavaScript**: Cytoscape.js, dagre, cytoscape-dagre (no CDN)
2. **Embedded CSS**: All styles inline
3. **Embedded Data**: Graph data as JSON in a `<script>` tag

### HTML Contract

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Terraform Plan Visualization - {timestamp}</title>
  <style>/* Embedded styles */</style>
</head>
<body>
  <div id="controls">
    <!-- Filter toggles -->
    <button data-filter="create">Create</button>
    <button data-filter="update">Update</button>
    <button data-filter="delete">Delete</button>
    <button data-filter="replace">Replace</button>
    <!-- Search -->
    <input type="text" id="search" placeholder="Search resources...">
    <!-- Layout toggle -->
    <select id="layout">
      <option value="dagre">Hierarchical</option>
      <option value="cose">Force-directed</option>
    </select>
  </div>
  <div id="cy"><!-- Cytoscape container --></div>
  <div id="details"><!-- Resource details panel --></div>
  
  <script>/* Embedded Cytoscape.js */</script>
  <script>/* Embedded dagre */</script>
  <script>/* Embedded cytoscape-dagre */</script>
  <script>
    const graphData = {/* Embedded graph JSON */};
    // Initialization code
  </script>
</body>
</html>
```

### Graph Data JSON Schema

```json
{
  "elements": [
    {
      "data": {
        "id": "aws_instance.web",
        "label": "aws_instance.web",
        "type": "aws_instance",
        "action": "create",
        "provider": "registry.terraform.io/hashicorp/aws",
        "module": null,
        "changed": []
      }
    },
    {
      "data": {
        "id": "aws_instance.web->aws_subnet.main",
        "source": "aws_instance.web",
        "target": "aws_subnet.main",
        "type": "implicit"
      }
    }
  ],
  "metadata": {
    "generated_at": "2026-01-11T14:30:22Z",
    "terraform_version": "1.5.0",
    "plan_format_version": "1.2",
    "total_resources": 15,
    "changes": {
      "create": 3,
      "update": 2,
      "delete": 1,
      "replace": 1,
      "no_change": 8
    }
  }
}
```
