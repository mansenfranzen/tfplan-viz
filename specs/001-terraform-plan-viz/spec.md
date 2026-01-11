# Feature Specification: Terraform Plan Visualizer

**Feature Branch**: `001-terraform-plan-viz`  
**Created**: 2026-01-11  
**Status**: Draft  
**Input**: User description: "Terraform plan visualization tool with CLI summary and interactive HTML DAG visualization"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - CLI Summary of Plan Changes (Priority: P1)

As a DevOps engineer reviewing a Terraform plan, I want to see a high-level summary of all changes (added, removed, changed, replaced resources) so that I can quickly understand the scope and impact of infrastructure changes without reading through verbose sequential output.

**Why this priority**: This is the core value proposition - providing immediate clarity on what will change. Without this, users must manually parse hundreds of lines of Terraform output. This delivers standalone value even without visualization.

**Independent Test**: Can be fully tested by running the tool against any Terraform plan JSON file and verifying the summary output shows correct counts and resource names grouped by change type.

**Acceptance Scenarios**:

1. **Given** a Terraform plan JSON file with mixed changes, **When** I run the CLI tool, **Then** I see a summary grouped by action type (add, remove, change, replace) with resource counts and names
2. **Given** a Terraform plan with no changes, **When** I run the CLI tool, **Then** I see a message indicating no changes detected
3. **Given** a Terraform plan with only additions, **When** I run the CLI tool, **Then** I see only the "add" section with the list of new resources
4. **Given** an invalid or corrupted plan file, **When** I run the CLI tool, **Then** I see a clear error message explaining the issue

---

### User Story 2 - Interactive HTML DAG Visualization (Priority: P2)

As a DevOps engineer working with complex infrastructure, I want to view Terraform plan changes as an interactive dependency graph (DAG) in a standalone HTML file so that I can visually understand resource relationships and identify the blast radius of changes.

**Why this priority**: This provides the visual understanding that makes large changes comprehensible. It depends on the same plan parsing as P1 but adds significant value for complex infrastructures. The standalone HTML ensures it works anywhere without servers.

**Note**: Complete dependency information requires both the plan JSON and the Terraform state file. The plan JSON contains resource changes but may not include full dependency relationships. The state file (`terraform.tfstate` or remote state) contains the complete resource graph with all dependencies.

**Independent Test**: Can be fully tested by generating an HTML file from a plan (and optionally state file) and opening it in a browser to verify nodes are displayed with correct colors/icons for change types and edges show dependencies.

**Acceptance Scenarios**:

1. **Given** a Terraform plan JSON file and state file, **When** I run the tool with visualization flag, **Then** a standalone HTML file is generated that opens in any browser without requiring a server
2. **Given** the generated HTML visualization, **When** I view it in a browser, **Then** I see resources as nodes colored by change type (green=add, red=remove, yellow=change, orange=replace)
3. **Given** the HTML visualization, **When** I hover over a resource node, **Then** I see details about the resource including what attributes will change
4. **Given** the HTML visualization, **When** resources have dependencies, **Then** I see directed edges showing the dependency relationships

---

### User Story 3 - Filter and Search in Visualization (Priority: P3)

As a DevOps engineer analyzing a large infrastructure change, I want to filter the visualization by change type or search for specific resources so that I can focus on the changes that matter most to me.

**Why this priority**: Enhances usability for large plans but is not essential for core functionality. Users can still get value from P1 and P2 without filtering.

**Independent Test**: Can be fully tested by generating a visualization with many resources and verifying filter controls hide/show nodes correctly and search highlights matching resources.

**Acceptance Scenarios**:

1. **Given** the HTML visualization with mixed changes, **When** I toggle the "additions" filter off, **Then** only removed, changed, and replaced resources are visible
2. **Given** the HTML visualization, **When** I type a resource name in the search box, **Then** matching resources are highlighted and non-matching resources are dimmed
3. **Given** the HTML visualization with filters applied, **When** I click "reset filters", **Then** all resources become visible again

---

### Edge Cases

- What happens when the plan file contains hundreds of resources? The visualization should remain performant and readable with zoom/pan capabilities.
- How does the system handle circular dependencies in the graph? Display them with distinct styling and a warning indicator.
- What happens when plan JSON format changes between Terraform versions? The tool should validate the JSON structure and provide clear version compatibility errors.
- How are resources with very long names displayed? Names should be truncated with full name visible on hover.

## Requirements *(mandatory)*

### Functional Requirements

**Input/Output**
- **FR-001**: System MUST accept Terraform plan output in JSON format (generated via `terraform plan -out=plan.tfplan && terraform show -json plan.tfplan`)
- **FR-002**: System MUST read plan JSON from file path or stdin
- **FR-002a**: System MUST optionally accept Terraform state file (local `terraform.tfstate` or JSON from `terraform state pull`) to extract complete dependency relationships
- **FR-002b**: System SHOULD extract dependencies from plan JSON when state file is not provided, with a warning that dependency graph may be incomplete
- **FR-003**: System MUST output CLI summary to stdout in human-readable format
- **FR-004**: System MUST generate a single self-contained HTML file for visualization (no external dependencies required at runtime)
- **FR-004a**: System MUST auto-generate output filename with timestamp by default (e.g., `plan-2026-01-11-143022.html`), with optional `--output` flag to override

**CLI Summary**
- **FR-005**: System MUST display resource counts grouped by action: create, destroy, update, replace
- **FR-006**: System MUST list resource addresses under each action group
- **FR-007**: System MUST display total number of changes as a single summary line
- **FR-008**: System MUST support machine-readable output format (JSON) via command flag

**Visualization**
- **FR-009**: System MUST render resources as nodes in a directed acyclic graph (DAG)
- **FR-009a**: System MUST support user-selectable layout: hierarchical (top-to-bottom) and force-directed, with hierarchical as default
- **FR-010**: System MUST visually distinguish change types using color coding (green=create, red=destroy, yellow=update, orange=replace, gray=no-change)
- **FR-010a**: System MUST hide unchanged resources by default, with a toggle control to show/hide them
- **FR-011**: System MUST display dependency relationships as directed edges between resource nodes
- **FR-012**: System MUST support interactive pan and zoom for navigating large graphs
- **FR-013**: System MUST show resource details (name, type, changed attributes) on hover or click
- **FR-014**: System MUST allow filtering nodes by change type via toggle controls
- **FR-015**: System MUST provide text search to find and highlight specific resources

**Error Handling**
- **FR-016**: System MUST validate input JSON structure and provide clear error messages for invalid input
- **FR-017**: System MUST handle empty plans (no changes) gracefully with appropriate messaging
- **FR-018**: System MUST warn users about unsupported Terraform plan format versions

### Key Entities

- **Resource**: A Terraform-managed infrastructure component with address (unique identifier), type, name, provider, and action (create/destroy/update/replace/no-op)
- **Resource Change**: Represents what will happen to a resource including before/after values and which attributes change
- **Dependency**: A directed relationship where one resource depends on another (must be created/updated first)
- **Plan Summary**: Aggregated counts of resources by action type with lists of affected resource addresses

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can understand the scope of infrastructure changes within 30 seconds of running the tool (vs. minutes of reading raw Terraform output)
- **SC-002**: CLI summary displays accurate counts matching the actual Terraform plan for 100% of valid input files
- **SC-003**: HTML visualization loads and renders interactively for plans with up to 500 resources within 5 seconds
- **SC-004**: Users can identify all resources affected by a change and their dependencies within 60 seconds using the visualization
- **SC-005**: Generated HTML file works offline in all major browsers (Chrome, Firefox, Safari, Edge) without requiring internet connectivity
- **SC-006**: First-time users can successfully generate both CLI summary and HTML visualization without documentation beyond `--help` output

## Assumptions

- Users have Terraform installed and can generate plan JSON files using standard Terraform commands
- Target users are DevOps engineers familiar with Terraform concepts (resources, dependencies, plan/apply workflow)
- Terraform plan JSON format follows documented structure (terraform.io/docs/internals/json-format.html)
- Plans of up to 500 resources represent typical large infrastructure; extremely large plans (1000+) may require pagination or performance optimization in future iterations

## Constraints

- **Distribution**: Python package installable via pip (`pip install tfplan-viz`)
- **Runtime**: Requires Python interpreter on user's system
- **Terraform Compatibility**: Supports Terraform 1.5+ plan JSON format only

## Clarifications

### Session 2026-01-11

- Q: Distribution & Installation Model → A: Python package installable via pip
- Q: Minimum Supported Terraform Version → A: Terraform 1.5+ only
- Q: Unchanged Resources in Visualization → A: User toggle to show/hide (default: hidden)
- Q: HTML Output Filename Convention → A: Auto-generate with timestamp, optional --output override
- Q: Graph Layout Algorithm → A: User selectable (hierarchical or force-directed), hierarchical default
