"""Terraform plan JSON models based on Terraform JSON output format v1.5+."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ChangeAction(str, Enum):
    """Terraform resource change actions."""

    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    NO_OP = "no-op"
    READ = "read"


class ResourceMode(str, Enum):
    """Terraform resource modes."""

    MANAGED = "managed"
    DATA = "data"


class Change(BaseModel):
    """Details of what will change for a resource."""

    actions: list[ChangeAction]
    before: dict[str, Any] | None = None
    after: dict[str, Any] | None = None
    after_unknown: dict[str, Any] | None = Field(default=None, alias="after_unknown")
    before_sensitive: dict[str, Any] | bool | None = Field(default=None, alias="before_sensitive")
    after_sensitive: dict[str, Any] | bool | None = Field(default=None, alias="after_sensitive")

    model_config = {"populate_by_name": True}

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


class ResourceChange(BaseModel):
    """Represents a single resource change in the plan."""

    address: str
    module_address: str | None = Field(default=None, alias="module_address")
    mode: ResourceMode
    type: str
    name: str
    provider_name: str = Field(alias="provider_name")
    change: Change

    model_config = {"populate_by_name": True}


class ConfigResource(BaseModel):
    """Resource configuration with dependency information."""

    address: str
    mode: ResourceMode
    type: str
    name: str
    depends_on: list[str] = Field(default_factory=list, alias="depends_on")
    expressions: dict[str, Any] = Field(default_factory=dict)

    model_config = {"populate_by_name": True}


class ModuleCall(BaseModel):
    """Module call in configuration."""

    source: str = ""
    expressions: dict[str, Any] = Field(default_factory=dict)
    module: "ConfigModule | None" = None

    model_config = {"populate_by_name": True}


class ConfigModule(BaseModel):
    """Module configuration with resources and dependencies."""

    resources: list[ConfigResource] = Field(default_factory=list)
    module_calls: dict[str, ModuleCall] = Field(default_factory=dict, alias="module_calls")

    model_config = {"populate_by_name": True}


class Configuration(BaseModel):
    """Contains dependency information from Terraform configuration."""

    root_module: ConfigModule = Field(alias="root_module")

    model_config = {"populate_by_name": True}


class PlannedValues(BaseModel):
    """Planned resource values."""

    root_module: dict[str, Any] | None = Field(default=None, alias="root_module")
    outputs: dict[str, Any] = Field(default_factory=dict)

    model_config = {"populate_by_name": True}


class TerraformPlan(BaseModel):
    """The top-level model for terraform show -json output."""

    format_version: str = Field(alias="format_version")
    terraform_version: str = Field(alias="terraform_version")
    resource_changes: list[ResourceChange] = Field(default_factory=list, alias="resource_changes")
    configuration: Configuration | None = None
    planned_values: PlannedValues | None = Field(default=None, alias="planned_values")
    prior_state: "TerraformState | None" = Field(default=None, alias="prior_state")

    model_config = {"populate_by_name": True}


# Import TerraformState at the end to avoid circular imports
from tfplan_viz.models.state import TerraformState  # noqa: E402, F401

# Update forward references
TerraformPlan.model_rebuild()
