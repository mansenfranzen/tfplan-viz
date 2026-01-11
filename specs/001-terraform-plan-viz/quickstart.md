# Quickstart: Terraform Plan Visualizer Development

**Feature**: 001-terraform-plan-viz  
**Date**: 2026-01-11

## Prerequisites

- Python 3.11+
- Terraform 1.5+ (for generating test fixtures)
- Git
- [uv](https://docs.astral.sh/uv/) (Python package manager)

## Initial Setup

### 1. Clone and Setup Python Environment

```bash
# Clone the repository
cd /workspaces/specit

# Create virtual environment and install dependencies with uv
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install in development mode
uv pip install -e ".[dev]"
```

### 2. Initialize Terraform Test Fixtures

Create local Terraform configurations for generating test plan/state files:

```bash
# Create fixtures directory
mkdir -p tests/fixtures/terraform/modules/mock-db

# Initialize Terraform
cd tests/fixtures/terraform
terraform init
```

### 3. Generate Test Data

```bash
cd tests/fixtures/terraform

# Generate plan JSON (no changes scenario)
terraform plan -out=tfplan
terraform show -json tfplan > ../plan-empty.json

# Apply to create state
terraform apply -auto-approve
terraform state pull > ../state.json

# Modify a resource to create update scenario
# Edit main.tf, change an input value, then:
terraform plan -out=tfplan
terraform show -json tfplan > ../plan-update.json

# Remove a resource for delete scenario
# Comment out a resource in main.tf, then:
terraform plan -out=tfplan
terraform show -json tfplan > ../plan-delete.json
```

---

## Test Terraform Configuration

### Main Configuration

Create `tests/fixtures/terraform/main.tf`:

```hcl
terraform {
  required_version = ">= 1.5.0"
}

# Base "network" resource
resource "terraform_data" "network" {
  input = "vpc-main"
}

# Dependent subnets
resource "terraform_data" "subnet_a" {
  input = "subnet-a"
  depends_on = [terraform_data.network]
}

resource "terraform_data" "subnet_b" {
  input = "subnet-b"
  depends_on = [terraform_data.network]
}

# Instance with implicit dependency
resource "terraform_data" "instance" {
  input = jsonencode({
    subnet = terraform_data.subnet_a.output
    name   = "web-server"
  })
}

# Module call
module "database" {
  source = "./modules/mock-db"
  vpc_id = terraform_data.network.output
}

# Null resource for replace scenarios
resource "null_resource" "provisioner" {
  triggers = {
    instance_id = terraform_data.instance.id
  }
}

# Local file for visibility
resource "local_file" "config" {
  content  = terraform_data.instance.output
  filename = "${path.module}/output/config.json"
}
```

### Mock Database Module

Create `tests/fixtures/terraform/modules/mock-db/main.tf`:

```hcl
variable "vpc_id" {
  type = string
}

resource "terraform_data" "db_instance" {
  input = "db-${var.vpc_id}"
}

resource "terraform_data" "db_replica" {
  input = "replica-${terraform_data.db_instance.output}"
}

output "endpoint" {
  value = terraform_data.db_instance.output
}
```

---

## Running the Tool

### CLI Summary

```bash
# From repo root with venv activated
tfplan-viz summary tests/fixtures/plan.json

# JSON output
tfplan-viz summary tests/fixtures/plan.json --format json

# From stdin
cat tests/fixtures/plan.json | tfplan-viz summary -
```

### Generate Visualization

```bash
# Basic visualization
tfplan-viz visualize tests/fixtures/plan.json

# With state for complete dependencies
tfplan-viz visualize tests/fixtures/plan.json --state tests/fixtures/state.json

# Custom output file
tfplan-viz visualize tests/fixtures/plan.json -o my-plan.html

# Force-directed layout
tfplan-viz visualize tests/fixtures/plan.json --layout force

# Show unchanged resources
tfplan-viz visualize tests/fixtures/plan.json --show-unchanged
```

### View Visualization

```bash
# Open generated HTML in browser
open plan-*.html  # macOS
xdg-open plan-*.html  # Linux
start plan-*.html  # Windows
```

---

## Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=tfplan_viz --cov-report=html

# Specific test file
pytest tests/unit/test_plan_parser.py

# Verbose output
pytest -v

# Run specific test
pytest tests/unit/test_plan_parser.py::test_parse_create_action
```

---

## Code Quality

```bash
# Type checking
mypy src/tfplan_viz

# Linting
ruff check src tests

# Format check
ruff format --check src tests

# Auto-format
ruff format src tests
```

---

## Project Structure

```
/workspaces/specit/
├── src/
│   └── tfplan_viz/
│       ├── __init__.py
│       ├── cli.py              # Typer CLI
│       ├── models/             # Pydantic models
│       ├── parser/             # Plan/state parsers
│       ├── graph/              # DAG construction
│       ├── output/             # Summary + HTML generation
│       └── assets/             # Embedded JS libraries
├── tests/
│   ├── fixtures/
│   │   ├── terraform/          # TF configs for generating fixtures
│   │   ├── plan.json           # Generated plan fixture
│   │   └── state.json          # Generated state fixture
│   ├── unit/
│   ├── integration/
│   └── contract/
├── pyproject.toml
└── specs/
    └── 001-terraform-plan-viz/
        ├── spec.md
        ├── plan.md
        ├── research.md
        ├── data-model.md
        ├── quickstart.md       # This file
        └── contracts/
```

---

## Common Development Tasks

### Add a New Test Fixture

1. Modify `tests/fixtures/terraform/main.tf`
2. Run `terraform plan -out=tfplan && terraform show -json tfplan > ../new-fixture.json`
3. Add corresponding test in `tests/unit/`

### Update Embedded JS Libraries

1. Download latest versions of cytoscape.js, dagre.js, cytoscape-dagre.js
2. Minify and place in `src/tfplan_viz/assets/`
3. Run visualization tests to verify

### Test Different Terraform Versions

```bash
# Use tfenv or asdf to switch versions
tfenv use 1.5.7
cd tests/fixtures/terraform
rm -rf .terraform .terraform.lock.hcl
terraform init
# Regenerate fixtures
```

---

## Troubleshooting

### "Module not found" when running tfplan-viz

```bash
# Ensure you're in the virtual environment
source .venv/bin/activate

# Reinstall in editable mode
uv pip install -e ".[dev]"
```

### Terraform init fails

```bash
# Clear Terraform cache
cd tests/fixtures/terraform
rm -rf .terraform .terraform.lock.hcl terraform.tfstate*
terraform init
```

### Tests fail with fixture not found

```bash
# Regenerate all fixtures
cd tests/fixtures/terraform
terraform init
terraform apply -auto-approve
terraform plan -out=tfplan
terraform show -json tfplan > ../plan.json
terraform state pull > ../state.json
```
