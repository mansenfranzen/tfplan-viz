# Test Fixtures

This directory contains test fixtures for the Terraform Plan Visualizer.

## JSON Fixtures

Pre-generated JSON files for testing:

- `plan-create.json` - Plan with all create actions (new infrastructure)
- `plan-mixed.json` - Plan with mixed actions (create, update, delete, replace)
- `plan-empty.json` - Plan with no changes (infrastructure up-to-date)
- `state.json` - Terraform state file with dependencies

## Terraform Configuration

The `terraform/` directory contains local Terraform configurations for generating test fixtures:

### Prerequisites

- Terraform 1.5+

### Generating Fixtures

```bash
cd tests/fixtures/terraform

# Initialize
terraform init

# Generate plan JSON (create scenario)
terraform plan -out=tfplan
terraform show -json tfplan > ../plan-create.json

# Apply to create state
terraform apply -auto-approve
terraform state pull > ../state.json

# Modify resources for update scenario
# Edit main.tf, change input values, then:
terraform plan -out=tfplan
terraform show -json tfplan > ../plan-update.json

# Remove a resource for delete scenario
# Comment out a resource in main.tf, then:
terraform plan -out=tfplan
terraform show -json tfplan > ../plan-delete.json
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

## Structure

```
fixtures/
├── plan-create.json      # All create actions
├── plan-mixed.json       # Mixed actions
├── plan-empty.json       # No changes
├── state.json            # State with dependencies
├── README.md             # This file
└── terraform/
    ├── main.tf           # Root module
    └── modules/
        └── mock-db/
            └── main.tf   # Mock database module
```
