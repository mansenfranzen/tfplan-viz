"""Plan summary output formatter."""

import json
from typing import Any

from pydantic import BaseModel, Field

from tfplan_viz.models.plan import TerraformPlan


class PlanSummary(BaseModel):
    """Aggregated summary for CLI output."""

    create: list[str] = Field(default_factory=list)
    update: list[str] = Field(default_factory=list)
    delete: list[str] = Field(default_factory=list)
    replace: list[str] = Field(default_factory=list)
    no_change: list[str] = Field(default_factory=list)

    @property
    def total_changes(self) -> int:
        """Total number of resources with changes."""
        return len(self.create) + len(self.update) + len(self.delete) + len(self.replace)

    def to_text(self) -> str:
        """Format as CLI text output with emoji indicators."""
        lines: list[str] = []

        if self.create:
            lines.append(f"✅ Create ({len(self.create)}):")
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

        if lines:
            lines.append(f"\nTotal: {self.total_changes} change(s)")
            return "\n".join(lines)
        else:
            return "No changes detected. Infrastructure is up-to-date."

    def to_json(self) -> dict[str, Any]:
        """Format as JSON output."""
        return {
            "create": sorted(self.create),
            "delete": sorted(self.delete),
            "update": sorted(self.update),
            "replace": sorted(self.replace),
            "total_changes": self.total_changes,
        }

    def to_json_string(self) -> str:
        """Format as JSON string output."""
        return json.dumps(self.to_json(), indent=2)


def extract_plan_summary(plan: TerraformPlan) -> PlanSummary:
    """Extract summary from Terraform plan by categorizing resources by action.

    Args:
        plan: Parsed TerraformPlan model

    Returns:
        PlanSummary with resources grouped by action type
    """
    summary = PlanSummary()

    for rc in plan.resource_changes:
        action_type = rc.change.action_type

        if action_type == "create":
            summary.create.append(rc.address)
        elif action_type == "delete":
            summary.delete.append(rc.address)
        elif action_type == "update":
            summary.update.append(rc.address)
        elif action_type == "replace":
            summary.replace.append(rc.address)
        elif action_type == "no-op":
            summary.no_change.append(rc.address)
        # read actions are typically ignored in summaries

    return summary


def format_text_summary(summary: PlanSummary) -> str:
    """Format summary as text output with emoji indicators.

    Args:
        summary: Plan summary to format

    Returns:
        Formatted text string
    """
    return summary.to_text()


def format_json_summary(summary: PlanSummary) -> str:
    """Format summary as JSON output.

    Args:
        summary: Plan summary to format

    Returns:
        JSON string
    """
    return summary.to_json_string()
