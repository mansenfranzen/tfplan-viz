# Terraform Plan Visualizer (tfplan-viz)

CLI summary and interactive DAG visualization for Terraform plans.

## Features

- **CLI Summary**: Display high-level summary of Terraform plan changes grouped by action type
- **Interactive Visualization**: Generate self-contained HTML DAG showing resource dependencies
- **Filter & Search**: Filter by change type and search for specific resources

## Installation

```bash
pip install tfplan-viz
```

## Usage

### CLI Summary

```bash
# Display text summary
tfplan-viz summary plan.json

# JSON output
tfplan-viz summary plan.json --format json

# Read from stdin
terraform show -json tfplan | tfplan-viz summary -
```

### Visualization

```bash
# Generate interactive HTML visualization
tfplan-viz visualize plan.json

# With state file for complete dependencies
tfplan-viz visualize plan.json --state terraform.tfstate

# Custom output file
tfplan-viz visualize plan.json -o infrastructure.html
```

## Development

```bash
# Clone and setup
git clone <repository>
cd tfplan-viz

# Create virtual environment
uv venv
source .venv/bin/activate

# Install in development mode
uv pip install -e ".[dev]"

# Run tests
pytest

# Type checking
mypy src/

# Linting
ruff check src/
```

## License

MIT
