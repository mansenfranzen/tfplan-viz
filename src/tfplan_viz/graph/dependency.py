"""Dependency graph construction and analysis."""

from typing import Any

from pydantic import BaseModel, Field

from tfplan_viz.models.plan import TerraformPlan
from tfplan_viz.models.state import TerraformState


class GraphNode(BaseModel):
    """Internal representation of a resource for DAG visualization."""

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


class GraphEdge(BaseModel):
    """Dependency edge between resources."""

    source: str  # Resource that depends
    target: str  # Resource depended upon
    type: str = "implicit"  # explicit or implicit
    is_circular: bool = False


class DependencyGraph(BaseModel):
    """Complete graph for visualization."""

    nodes: list[GraphNode]
    edges: list[GraphEdge]
    has_circular_deps: bool = False

    def to_cytoscape_elements(self) -> dict[str, Any]:
        """Convert to Cytoscape.js elements format."""
        # Color mapping for actions
        action_colors = {
            "create": "#4CAF50",
            "update": "#FFC107",
            "delete": "#f44336",
            "replace": "#FF9800",
            "no-op": "#9E9E9E",
            "read": "#2196F3",
        }

        border_colors = {
            "create": "#388E3C",
            "update": "#FFA000",
            "delete": "#D32F2F",
            "replace": "#F57C00",
            "no-op": "#757575",
            "read": "#1976D2",
        }

        elements = []

        # Add nodes
        for node in self.nodes:
            elements.append(
                {
                    "data": {
                        "id": node.id,
                        "label": node.display_name,
                        "address": node.id,
                        "type": node.type,
                        "name": node.name,
                        "action": node.action,
                        "provider": node.provider,
                        "module": node.module,
                        "color": action_colors.get(node.action, "#9E9E9E"),
                        "borderColor": border_colors.get(node.action, "#757575"),
                        "before": node.attributes_before,
                        "after": node.attributes_after,
                        "changed": node.changed_attributes,
                    }
                }
            )

        # Add edges
        for edge in self.edges:
            edge_data: dict[str, Any] = {
                "id": f"{edge.source}->{edge.target}",
                "source": edge.source,
                "target": edge.target,
                "type": edge.type,
            }
            edge_entry: dict[str, Any] = {"data": edge_data}
            if edge.is_circular:
                edge_entry["classes"] = "circular"
            elements.append(edge_entry)

        return {"elements": elements}


def extract_dependencies_from_plan(plan: TerraformPlan) -> dict[str, set[str]]:
    """Extract dependency information from plan configuration block.

    Args:
        plan: Parsed TerraformPlan model

    Returns:
        Dict mapping resource address to set of addresses it depends on
    """
    dependencies: dict[str, set[str]] = {}

    if plan.configuration is None:
        return dependencies

    def process_module(module: Any, module_prefix: str = "") -> None:
        """Process a module and its resources."""
        for resource in module.resources:
            # Build full address
            if module_prefix:
                address = f"{module_prefix}.{resource.type}.{resource.name}"
            else:
                address = f"{resource.type}.{resource.name}"

            deps: set[str] = set()

            # Explicit depends_on
            for dep in resource.depends_on:
                if module_prefix and not dep.startswith("module."):
                    # Handle module-relative references
                    dep = f"{module_prefix}.{dep}"
                deps.add(dep)

            # Implicit dependencies from expressions
            for _expr_name, expr_value in resource.expressions.items():
                if isinstance(expr_value, dict) and "references" in expr_value:
                    for ref in expr_value["references"]:
                        # Extract the resource reference
                        ref_addr = _extract_resource_from_reference(ref, module_prefix)
                        if ref_addr and ref_addr != address:
                            deps.add(ref_addr)

            dependencies[address] = deps

        # Process nested modules
        for mod_name, mod_call in module.module_calls.items():
            if module_prefix:
                nested_prefix = f"{module_prefix}.module.{mod_name}"
            else:
                nested_prefix = f"module.{mod_name}"
            if mod_call.module:
                process_module(mod_call.module, nested_prefix)

    process_module(plan.configuration.root_module)
    return dependencies


def _extract_resource_from_reference(ref: str, module_prefix: str) -> str | None:
    """Extract resource address from a Terraform reference string.

    Examples:
        "terraform_data.network.output" -> "terraform_data.network"
        "var.vpc_id" -> None (not a resource)
        "module.db.terraform_data.instance" -> "module.db.terraform_data.instance"
    """
    # Skip variable and local references
    if ref.startswith("var.") or ref.startswith("local.") or ref.startswith("data."):
        return None

    # Match resource pattern: type.name or module.x.type.name
    parts = ref.split(".")

    if len(parts) >= 2:
        # Check for module prefix
        if parts[0] == "module":
            # Find the resource type.name after module path
            # module.x.type.name.attr -> module.x.type.name
            for i in range(1, len(parts) - 1):
                if (
                    parts[i] != "module"
                    and i + 1 < len(parts)
                    and not parts[i + 1].startswith("module")
                ):
                    # Check if next part looks like a resource name
                    return ".".join(parts[: i + 2])
            return None
        else:
            # Simple type.name reference
            resource_addr = f"{parts[0]}.{parts[1]}"
            if module_prefix:
                return f"{module_prefix}.{resource_addr}"
            return resource_addr

    return None


def extract_dependencies_from_state(state: TerraformState) -> dict[str, set[str]]:
    """Extract dependency information from Terraform state.

    Args:
        state: Parsed TerraformState model

    Returns:
        Dict mapping resource address to set of addresses it depends on
    """
    dependencies: dict[str, set[str]] = {}

    for resource in state.resources:
        address = resource.address
        deps: set[str] = set()

        for instance in resource.instances:
            for dep in instance.dependencies:
                deps.add(dep)

        dependencies[address] = deps

    return dependencies


def detect_circular_dependencies(dependencies: dict[str, set[str]]) -> list[tuple[str, str]]:
    """Detect circular dependencies in the graph.

    Args:
        dependencies: Dict mapping resource address to dependencies

    Returns:
        List of (source, target) tuples that form circular dependencies
    """
    circular_edges: list[tuple[str, str]] = []
    visited: set[str] = set()
    rec_stack: set[str] = set()
    path: list[str] = []

    def dfs(node: str) -> bool:
        visited.add(node)
        rec_stack.add(node)
        path.append(node)

        for dep in dependencies.get(node, set()):
            if dep not in visited:
                if dfs(dep):
                    return True
            elif dep in rec_stack:
                # Found a cycle
                cycle_start = path.index(dep)
                for i in range(cycle_start, len(path)):
                    src = path[i]
                    tgt = path[i + 1] if i + 1 < len(path) else dep
                    circular_edges.append((src, tgt))
                return True

        path.pop()
        rec_stack.remove(node)
        return False

    for node in dependencies:
        if node not in visited:
            dfs(node)

    return circular_edges


def build_dependency_graph(
    plan: TerraformPlan,
    state: TerraformState | None = None,
    include_unchanged: bool = False,
    warn_callback: Any = None,
) -> DependencyGraph:
    """Build a complete dependency graph from plan and optional state.

    Args:
        plan: Parsed TerraformPlan model
        state: Optional TerraformState model for complete dependencies
        include_unchanged: Whether to include unchanged resources
        warn_callback: Callback function for warnings (e.g., typer.echo)

    Returns:
        DependencyGraph with nodes and edges
    """
    nodes: list[GraphNode] = []
    node_addresses: set[str] = set()

    # Build nodes from resource changes
    for rc in plan.resource_changes:
        action = rc.change.action_type

        # Skip unchanged unless requested
        if action == "no-op" and not include_unchanged:
            continue

        # Calculate changed attributes
        changed_attrs: list[str] = []
        if rc.change.before and rc.change.after:
            before_keys = set(rc.change.before.keys())
            after_keys = set(rc.change.after.keys())
            for key in before_keys | after_keys:
                before_val = rc.change.before.get(key)
                after_val = rc.change.after.get(key)
                if before_val != after_val:
                    changed_attrs.append(key)

        node = GraphNode(
            id=rc.address,
            type=rc.type,
            name=rc.name,
            module=rc.module_address,
            action=action,
            provider=rc.provider_name,
            attributes_before=rc.change.before,
            attributes_after=rc.change.after,
            changed_attributes=changed_attrs,
        )
        nodes.append(node)
        node_addresses.add(rc.address)

    # Extract dependencies
    if state:
        dependencies = extract_dependencies_from_state(state)
    else:
        dependencies = extract_dependencies_from_plan(plan)
        if warn_callback:
            warn_callback(
                "Warning: No state file provided. Dependencies may be incomplete. "
                "Use --state to provide a state file for complete dependency information."
            )

    # Detect circular dependencies
    circular_edges = detect_circular_dependencies(dependencies)
    circular_edge_set = set(circular_edges)

    # Build edges
    edges: list[GraphEdge] = []
    for source, deps in dependencies.items():
        if source not in node_addresses:
            continue

        for target in deps:
            if target not in node_addresses:
                continue

            is_circular = (source, target) in circular_edge_set
            edge = GraphEdge(
                source=source,
                target=target,
                type="explicit"
                if target
                in (
                    plan.configuration.root_module.resources[0].depends_on
                    if plan.configuration and plan.configuration.root_module.resources
                    else []
                )
                else "implicit",
                is_circular=is_circular,
            )
            edges.append(edge)

    return DependencyGraph(
        nodes=nodes,
        edges=edges,
        has_circular_deps=len(circular_edges) > 0,
    )
