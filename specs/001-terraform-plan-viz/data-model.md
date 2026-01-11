# Data Model: Terraform Plan Visualizer

**Feature**: 001-terraform-plan-viz  
**Date**: 2026-01-11

## Overview

This document defines the Pydantic models for parsing Terraform plan and state JSON files. All models follow Terraform's documented JSON output format for version 1.5+.

---

## Core Enums

### ChangeAction

```python
from enum import Enum

class ChangeAction(str, Enum):
    """Terraform resource change actions."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    NO_OP = "no-op"
    READ = "read"
```

### ResourceMode

```python
class ResourceMode(str, Enum):
    """Terraform resource modes."""
    MANAGED = "managed"
    DATA = "data"
```

---

## Plan JSON Models

### TerraformPlan (Root)

The top-level model for `terraform show -json` output.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `format_version` | `str` | Yes | JSON format version (e.g., "1.0", "1.1", "1.2") |
| `terraform_version` | `str` | Yes | Terraform version that created the plan |
| `resource_changes` | `list[ResourceChange]` | No | List of resource changes |
| `configuration` | `Configuration \| None` | No | Configuration block with dependencies |
| `planned_values` | `PlannedValues \| None` | No | Planned resource values |
| `prior_state` | `TerraformState \| None` | No | State before changes |

```python
from pydantic import BaseModel, Field
from typing import Any

class TerraformPlan(BaseModel):
    format_version: str = Field(alias="format_version")
    terraform_version: str = Field(alias="terraform_version")
    resource_changes: list["ResourceChange"] = Field(default_factory=list, alias="resource_changes")
    configuration: "Configuration | None" = None
    planned_values: "PlannedValues | None" = Field(default=None, alias="planned_values")
    prior_state: "TerraformState | None" = Field(default=None, alias="prior_state")
```

### ResourceChange

Represents a single resource change in the plan.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `address` | `str` | Yes | Full resource address (e.g., `module.vpc.aws_subnet.main`) |
| `module_address` | `str \| None` | No | Module path if in a module |
| `mode` | `ResourceMode` | Yes | `managed` or `data` |
| `type` | `str` | Yes | Resource type (e.g., `aws_instance`) |
| `name` | `str` | Yes | Resource name |
| `provider_name` | `str` | Yes | Provider registry address |
| `change` | `Change` | Yes | Details of the change |

```python
class ResourceChange(BaseModel):
    address: str
    module_address: str | None = Field(default=None, alias="module_address")
    mode: ResourceMode
    type: str
    name: str
    provider_name: str = Field(alias="provider_name")
    change: "Change"
```

### Change

Details of what will change for a resource.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `actions` | `list[ChangeAction]` | Yes | Actions to perform (1 or 2 elements) |
| `before` | `dict \| None` | No | Attribute values before change |
| `after` | `dict \| None` | No | Attribute values after change |
| `after_unknown` | `dict \| None` | No | Attributes unknown until apply |
| `before_sensitive` | `dict \| None` | No | Sensitive attributes before |
| `after_sensitive` | `dict \| None` | No | Sensitive attributes after |

```python
class Change(BaseModel):
    actions: list[ChangeAction]
    before: dict[str, Any] | None = None
    after: dict[str, Any] | None = None
    after_unknown: dict[str, Any] | None = Field(default=None, alias="after_unknown")
    before_sensitive: dict[str, Any] | None = Field(default=None, alias="before_sensitive")
    after_sensitive: dict[str, Any] | None = Field(default=None, alias="after_sensitive")
    
    @property
    def action_type(self) -> str:
        """Get simplified action type for visualization."""
        if self.actions == [ChangeAction.CREATE]:
            return "create"
        elif self.actions == [ChangeAction.DELETE]:
            return "delete"
        elif self.actions == [ChangeAction.UPDATE]:
            return "update"
        elif set(self.actions) == {ChangeAction.CREATE, ChangeAction.DELETE}:
            return "replace"
        elif self.actions == [ChangeAction.NO_OP]:
            return "no-op"
        elif self.actions == [ChangeAction.READ]:
            return "read"
        return "unknown"
```

### Configuration

Contains dependency information from Terraform configuration.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `root_module` | `ConfigModule` | Yes | Root module configuration |

```python
class Configuration(BaseModel):
    root_module: "ConfigModule" = Field(alias="root_module")
```

### ConfigModule

Module configuration with resources and dependencies.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `resources` | `list[ConfigResource]` | No | Resource configurations |
| `module_calls` | `dict[str, ModuleCall]` | No | Child module calls |

```python
class ConfigModule(BaseModel):
    resources: list["ConfigResource"] = Field(default_factory=list)
    module_calls: dict[str, "ModuleCall"] = Field(default_factory=dict, alias="module_calls")
```

### ConfigResource

Resource configuration with dependency information.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `address` | `str` | Yes | Resource address within module |
| `mode` | `ResourceMode` | Yes | managed or data |
| `type` | `str` | Yes | Resource type |
| `name` | `str` | Yes | Resource name |
| `depends_on` | `list[str]` | No | Explicit dependencies |
| `expressions` | `dict` | No | Attribute expressions (contain implicit deps) |

```python
class ConfigResource(BaseModel):
    address: str
    mode: ResourceMode
    type: str
    name: str
    depends_on: list[str] = Field(default_factory=list, alias="depends_on")
    expressions: dict[str, Any] = Field(default_factory=dict)
```

---

## State JSON Models

### TerraformState (Root)

The top-level model for `terraform.tfstate` or `terraform state pull` output.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `version` | `int` | Yes | State file format version (currently 4) |
| `terraform_version` | `str` | Yes | Terraform version |
| `serial` | `int` | Yes | State serial number |
| `lineage` | `str` | Yes | Unique state lineage ID |
| `resources` | `list[StateResource]` | No | Resource instances |
| `outputs` | `dict` | No | Output values |

```python
class TerraformState(BaseModel):
    version: int
    terraform_version: str = Field(alias="terraform_version")
    serial: int
    lineage: str
    resources: list["StateResource"] = Field(default_factory=list)
    outputs: dict[str, Any] = Field(default_factory=dict)
```

### StateResource

Resource in Terraform state.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `mode` | `ResourceMode` | Yes | managed or data |
| `type` | `str` | Yes | Resource type |
| `name` | `str` | Yes | Resource name |
| `provider` | `str` | Yes | Provider string |
| `module` | `str \| None` | No | Module path |
| `instances` | `list[ResourceInstance]` | Yes | Resource instances |

```python
class StateResource(BaseModel):
    mode: ResourceMode
    type: str
    name: str
    provider: str
    module: str | None = None
    instances: list["ResourceInstance"]
    
    @property
    def address(self) -> str:
        """Full resource address."""
        base = f"{self.type}.{self.name}"
        if self.module:
            return f"{self.module}.{base}"
        return base
```

### ResourceInstance

Individual instance of a resource (for count/for_each).

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `schema_version` | `int` | Yes | Schema version |
| `attributes` | `dict` | Yes | Resource attributes |
| `dependencies` | `list[str]` | No | Resolved dependencies |
| `index_key` | `str \| int \| None` | No | Index for count/for_each |

```python
class ResourceInstance(BaseModel):
    schema_version: int = Field(alias="schema_version")
    attributes: dict[str, Any]
    dependencies: list[str] = Field(default_factory=list)
    index_key: str | int | None = Field(default=None, alias="index_key")
```

---

## Domain Models (Internal)

### GraphNode

Internal representation of a resource for DAG visualization.

| Field | Type | Description |
|-------|------|-------------|
| `id` | `str` | Unique identifier (resource address) |
| `type` | `str` | Resource type |
| `name` | `str` | Resource name |
| `module` | `str \| None` | Module path if applicable |
| `action` | `str` | create, update, delete, replace, no-op |
| `provider` | `str` | Provider name |
| `attributes_before` | `dict \| None` | Before values |
| `attributes_after` | `dict \| None` | After values |
| `changed_attributes` | `list[str]` | List of changed attribute names |

```python
class GraphNode(BaseModel):
    id: str  # Resource address
    type: str
    name: str
    module: str | None = None
    action: str  # create, update, delete, replace, no-op
    provider: str
    attributes_before: dict[str, Any] | None = None
    attributes_after: dict[str, Any] | None = None
    changed_attributes: list[str] = Field(default_factory=list)
    
    @property
    def display_name(self) -> str:
        """Truncated name for display."""
        if len(self.id) > 40:
            return self.id[:37] + "..."
        return self.id
```

### GraphEdge

Dependency edge between resources.

| Field | Type | Description |
|-------|------|-------------|
| `source` | `str` | Source resource address (depends on target) |
| `target` | `str` | Target resource address (depended upon) |
| `type` | `str` | Dependency type: explicit, implicit |

```python
class GraphEdge(BaseModel):
    source: str  # Resource that depends
    target: str  # Resource depended upon
    type: str = "implicit"  # explicit or implicit
```

### DependencyGraph

Complete graph for visualization.

| Field | Type | Description |
|-------|------|-------------|
| `nodes` | `list[GraphNode]` | All resource nodes |
| `edges` | `list[GraphEdge]` | All dependency edges |

```python
class DependencyGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    
    def to_cytoscape_elements(self) -> list[dict]:
        """Convert to Cytoscape.js elements format."""
        elements = []
        
        # Add nodes
        for node in self.nodes:
            elements.append({
                "data": {
                    "id": node.id,
                    "label": node.display_name,
                    "type": node.type,
                    "action": node.action,
                    "provider": node.provider,
                    "module": node.module,
                    "changed": node.changed_attributes,
                }
            })
        
        # Add edges
        for edge in self.edges:
            elements.append({
                "data": {
                    "id": f"{edge.source}->{edge.target}",
                    "source": edge.source,
                    "target": edge.target,
                    "type": edge.type,
                }
            })
        
        return elements
```

---

## Summary Output Models

### PlanSummary

Aggregated summary for CLI output.

| Field | Type | Description |
|-------|------|-------------|
| `create` | `list[str]` | Resources to create |
| `update` | `list[str]` | Resources to update |
| `delete` | `list[str]` | Resources to delete |
| `replace` | `list[str]` | Resources to replace |
| `no_change` | `list[str]` | Unchanged resources |
| `total_changes` | `int` | Total resources with changes |

```python
class PlanSummary(BaseModel):
    create: list[str] = Field(default_factory=list)
    update: list[str] = Field(default_factory=list)
    delete: list[str] = Field(default_factory=list)
    replace: list[str] = Field(default_factory=list)
    no_change: list[str] = Field(default_factory=list)
    
    @property
    def total_changes(self) -> int:
        return len(self.create) + len(self.update) + len(self.delete) + len(self.replace)
    
    def to_text(self) -> str:
        """Format as CLI text output."""
        lines = []
        
        if self.create:
            lines.append(f"\n✅ Create ({len(self.create)}):")
            for addr in sorted(self.create):
                lines.append(f"  + {addr}")
        
        if self.delete:
            lines.append(f"\n❌ Destroy ({len(self.delete)}):")
            for addr in sorted(self.delete):
                lines.append(f"  - {addr}")
        
        if self.update:
            lines.append(f"\n🔄 Update ({len(self.update)}):")
            for addr in sorted(self.update):
                lines.append(f"  ~ {addr}")
        
        if self.replace:
            lines.append(f"\n♻️  Replace ({len(self.replace)}):")
            for addr in sorted(self.replace):
                lines.append(f"  -/+ {addr}")
        
        lines.append(f"\nTotal: {self.total_changes} change(s)")
        
        return "\n".join(lines) if lines else "No changes detected."
    
    def to_json(self) -> dict:
        """Format as JSON output."""
        return {
            "create": self.create,
            "update": self.update,
            "delete": self.delete,
            "replace": self.replace,
            "total_changes": self.total_changes,
        }
```

---

## Validation Rules

### Plan Format Version

```python
SUPPORTED_FORMAT_VERSIONS = {"1.0", "1.1", "1.2"}

def validate_format_version(plan: TerraformPlan) -> None:
    if plan.format_version not in SUPPORTED_FORMAT_VERSIONS:
        raise ValueError(
            f"Unsupported plan format version: {plan.format_version}. "
            f"Supported: {', '.join(SUPPORTED_FORMAT_VERSIONS)}"
        )
```

### State File Version

```python
SUPPORTED_STATE_VERSION = 4

def validate_state_version(state: TerraformState) -> None:
    if state.version != SUPPORTED_STATE_VERSION:
        raise ValueError(
            f"Unsupported state version: {state.version}. "
            f"Supported: {SUPPORTED_STATE_VERSION}"
        )
```

---

## Entity Relationships

```
TerraformPlan
├── resource_changes[] ─────► ResourceChange
│                              └── change ────► Change (actions, before, after)
├── configuration ──────────► Configuration
│                              └── root_module ► ConfigModule
│                                                ├── resources[] ► ConfigResource (depends_on)
│                                                └── module_calls{}
└── prior_state ────────────► TerraformState

TerraformState
└── resources[] ────────────► StateResource
                              └── instances[] ─► ResourceInstance (dependencies[])

DependencyGraph (Internal)
├── nodes[] ────────────────► GraphNode (derived from ResourceChange)
└── edges[] ────────────────► GraphEdge (derived from dependencies)
```
