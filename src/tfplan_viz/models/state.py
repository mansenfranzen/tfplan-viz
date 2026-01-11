"""Terraform state JSON models."""

from typing import Any

from pydantic import BaseModel, Field

from tfplan_viz.models.plan import ResourceMode


class ResourceInstance(BaseModel):
    """Individual instance of a resource (for count/for_each)."""

    schema_version: int = Field(alias="schema_version")
    attributes: dict[str, Any]
    dependencies: list[str] = Field(default_factory=list)
    index_key: str | int | None = Field(default=None, alias="index_key")

    model_config = {"populate_by_name": True}


class StateResource(BaseModel):
    """Resource in Terraform state."""

    mode: ResourceMode
    type: str
    name: str
    provider: str
    module: str | None = None
    instances: list[ResourceInstance]

    @property
    def address(self) -> str:
        """Full resource address."""
        base = f"{self.type}.{self.name}"
        if self.module:
            return f"{self.module}.{base}"
        return base


class TerraformState(BaseModel):
    """The top-level model for terraform.tfstate or terraform state pull output."""

    version: int
    terraform_version: str = Field(alias="terraform_version")
    serial: int
    lineage: str
    resources: list[StateResource] = Field(default_factory=list)
    outputs: dict[str, Any] = Field(default_factory=dict)

    model_config = {"populate_by_name": True}
