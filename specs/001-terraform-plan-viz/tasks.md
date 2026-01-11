# Tasks: Terraform Plan Visualizer

**Input**: Design documents from `/specs/001-terraform-plan-viz/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/cli.md ✅, quickstart.md ✅

**Tests**: Included for critical paths per constitution test-first requirement.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Based on plan.md structure:
- Source: `src/tfplan_viz/`
- Tests: `tests/`
- Assets: `src/tfplan_viz/assets/`

---

## Phase 1: Setup (Project Initialization)

**Purpose**: Initialize project structure and dependencies

- [X] T001 Create project directory structure per plan.md in src/tfplan_viz/
- [X] T002 Create pyproject.toml with dependencies (typer>=0.9.0, pydantic>=2.0.0) and dev dependencies (pytest, mypy, ruff)
- [X] T003 [P] Create src/tfplan_viz/__init__.py with version info
- [X] T004 [P] Create empty module __init__.py files in src/tfplan_viz/models/, src/tfplan_viz/parser/, src/tfplan_viz/graph/, src/tfplan_viz/output/
- [X] T005 [P] Download and embed Cytoscape.js libraries in src/tfplan_viz/assets/ (cytoscape.min.js, dagre.min.js, cytoscape-dagre.min.js)
- [X] T006 [P] Create HTML template file in src/tfplan_viz/assets/template.html

---

## Phase 2: Foundational (Core Models & Parsers)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core Enums and Base Models

- [X] T007 [P] Create ChangeAction enum in src/tfplan_viz/models/plan.py
- [X] T008 [P] Create ResourceMode enum in src/tfplan_viz/models/plan.py
- [X] T009 Create Change model with actions, before, after, action_type property in src/tfplan_viz/models/plan.py
- [X] T010 Create ResourceChange model with address, mode, type, name, provider_name, change in src/tfplan_viz/models/plan.py
- [X] T011 Create Configuration, ConfigModule, ConfigResource models in src/tfplan_viz/models/plan.py
- [X] T012 Create TerraformPlan root model in src/tfplan_viz/models/plan.py

### State Models

- [X] T013 [P] Create ResourceInstance model in src/tfplan_viz/models/state.py
- [X] T014 [P] Create StateResource model with address property in src/tfplan_viz/models/state.py
- [X] T015 Create TerraformState root model in src/tfplan_viz/models/state.py

### Domain Models (Internal)

- [X] T016 [P] Create GraphNode model with display_name property in src/tfplan_viz/graph/dependency.py
- [X] T017 [P] Create GraphEdge model in src/tfplan_viz/graph/dependency.py
- [X] T018 Create DependencyGraph model with to_cytoscape_elements method in src/tfplan_viz/graph/dependency.py

### Parsers

- [X] T019 Implement plan parser with format version validation (1.0, 1.1, 1.2) in src/tfplan_viz/parser/plan_parser.py
- [X] T020 Implement state parser with version validation (version 4) in src/tfplan_viz/parser/state_parser.py
- [X] T021 [P] Create stdin/file reading utility function in src/tfplan_viz/parser/__init__.py

### Summary Model

- [X] T022 Create PlanSummary model with to_text and to_json methods in src/tfplan_viz/output/summary.py

### Unit Tests for Foundation

- [X] T022a [P] Create test fixtures: valid plan JSON in tests/fixtures/plan-create.json
- [X] T022b [P] Create test fixtures: plan with mixed changes in tests/fixtures/plan-mixed.json
- [X] T022c [P] Create test fixtures: empty plan (no changes) in tests/fixtures/plan-empty.json
- [X] T022d [P] Create test fixtures: state file in tests/fixtures/state.json
- [X] T022e [P] Write unit tests for plan parser in tests/unit/test_plan_parser.py
- [X] T022f [P] Write unit tests for state parser in tests/unit/test_state_parser.py

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - CLI Summary of Plan Changes (Priority: P1) 🎯 MVP

**Goal**: Display high-level summary of Terraform plan changes grouped by action type (create, destroy, update, replace)

**Independent Test**: Run `tfplan-viz summary tests/fixtures/plan.json` and verify output shows correct counts and resource names grouped by change type

### CLI Infrastructure

- [X] T023 [US1] Create Typer app with version flag in src/tfplan_viz/cli.py
- [X] T024 [US1] Implement `summary` command with PLAN_FILE argument in src/tfplan_viz/cli.py
- [X] T025 [US1] Add --format option (text|json) to summary command in src/tfplan_viz/cli.py

### Summary Logic

- [X] T026 [US1] Implement extract_plan_summary function that categorizes resources by action in src/tfplan_viz/output/summary.py
- [X] T027 [US1] Implement format_text_summary with emoji indicators (✅, ❌, 🔄, ♻️) in src/tfplan_viz/output/summary.py
- [X] T028 [US1] Implement format_json_summary for machine-readable output in src/tfplan_viz/output/summary.py

### Error Handling for US1

- [X] T029 [US1] Add error handling for invalid JSON with clear messages in src/tfplan_viz/cli.py
- [X] T030 [US1] Add error handling for unsupported format versions (exit code 2) in src/tfplan_viz/cli.py
- [X] T031 [US1] Add handling for empty plans (no changes) with appropriate message in src/tfplan_viz/cli.py
- [X] T032 [US1] Add stdin support (using `-` as PLAN_FILE) in src/tfplan_viz/cli.py

### Tests for User Story 1

- [X] T032a [US1] Write integration tests for summary command in tests/integration/test_cli_summary.py
- [X] T032b [US1] Write contract tests for JSON output format in tests/contract/test_summary_output.py

**Checkpoint**: User Story 1 complete - CLI summary is fully functional and testable independently

---

## Phase 4: User Story 2 - Interactive HTML DAG Visualization (Priority: P2)

**Goal**: Generate self-contained HTML file with interactive DAG showing resource dependencies and change types

**Independent Test**: Run `tfplan-viz visualize tests/fixtures/plan.json` and open the HTML in a browser to verify nodes display with correct colors and edges show dependencies

### Visualization Command

- [X] T033 [US2] Implement `visualize` command with PLAN_FILE argument in src/tfplan_viz/cli.py
- [X] T034 [US2] Add --state option for Terraform state file in src/tfplan_viz/cli.py
- [X] T035 [US2] Add --output option with auto-generated filename (plan-YYYY-MM-DD-HHMMSS.html) in src/tfplan_viz/cli.py
- [X] T036 [US2] Add --layout option (hierarchical|force) defaulting to hierarchical in src/tfplan_viz/cli.py
- [X] T037 [US2] Add --show-unchanged flag to include unchanged resources in src/tfplan_viz/cli.py

### Dependency Graph Construction

- [X] T038 [US2] Implement extract_dependencies_from_plan (configuration block) in src/tfplan_viz/graph/dependency.py
- [X] T039 [US2] Implement extract_dependencies_from_state (instances[].dependencies) in src/tfplan_viz/graph/dependency.py
- [X] T040 [US2] Implement build_dependency_graph combining plan changes and dependencies in src/tfplan_viz/graph/dependency.py
- [X] T041 [US2] Add warning when state file not provided (dependencies may be incomplete) in src/tfplan_viz/graph/dependency.py
- [X] T041a [US2] Implement circular dependency detection with distinct edge styling in src/tfplan_viz/graph/dependency.py
- [X] T041b [US2] Add warning indicator in HTML when circular dependencies detected in src/tfplan_viz/output/html.py

### HTML Generation

- [X] T042 [US2] Implement HTML template with embedded CSS styles in src/tfplan_viz/output/html.py
- [X] T043 [US2] Implement Cytoscape.js initialization with color coding (green=create, red=delete, yellow=update, orange=replace, gray=no-change) in src/tfplan_viz/output/html.py
- [X] T044 [US2] Implement dagre (hierarchical) layout configuration in src/tfplan_viz/output/html.py
- [X] T045 [US2] Implement CoSE (force-directed) layout configuration in src/tfplan_viz/output/html.py
- [X] T046 [US2] Implement pan/zoom controls in HTML template in src/tfplan_viz/output/html.py
- [X] T047 [US2] Implement hover tooltip showing resource details (name, type, changed attributes) in src/tfplan_viz/output/html.py
- [X] T048 [US2] Implement click handler showing full resource details in sidebar panel in src/tfplan_viz/output/html.py
- [X] T049 [US2] Implement render_html function that embeds JS libraries and graph data in src/tfplan_viz/output/html.py
- [X] T050 [US2] Add metadata to generated HTML (generated_at, terraform_version, total_resources, change counts) in src/tfplan_viz/output/html.py

### Error Handling for US2

- [X] T051 [US2] Add error handling for failed file write (exit code 3) in src/tfplan_viz/cli.py
- [X] T052 [US2] Add stdin support for visualize command in src/tfplan_viz/cli.py

### Tests for User Story 2

- [X] T052a [US2] Write integration tests for visualize command in tests/integration/test_cli_visualize.py
- [X] T052b [US2] Write contract tests for HTML output structure in tests/contract/test_html_output.py
- [X] T052c [US2] Write performance test for 500-node graph rendering in tests/contract/test_performance.py

**Checkpoint**: User Story 2 complete - HTML visualization is fully functional and testable independently

---

## Phase 5: User Story 3 - Filter and Search in Visualization (Priority: P3)

**Goal**: Add filter controls and search functionality to the HTML visualization

**Independent Test**: Generate visualization, toggle filter buttons to hide/show change types, use search to find and highlight specific resources

### Filter Controls

- [X] T053 [US3] Add filter toggle buttons (Create, Update, Delete, Replace, No-Change) to HTML template in src/tfplan_viz/output/html.py
- [X] T054 [US3] Implement JavaScript filter logic to hide/show nodes by change type in src/tfplan_viz/output/html.py
- [X] T055 [US3] Add "Reset Filters" button to show all resources in src/tfplan_viz/output/html.py
- [X] T056 [US3] Implement filter state persistence (button active/inactive styling) in src/tfplan_viz/output/html.py

### Search Functionality

- [X] T057 [US3] Add search input box to HTML template in src/tfplan_viz/output/html.py
- [X] T058 [US3] Implement real-time search highlighting matching resources in src/tfplan_viz/output/html.py
- [X] T059 [US3] Implement dimming of non-matching resources during search in src/tfplan_viz/output/html.py
- [X] T060 [US3] Add clear search button to reset highlighting in src/tfplan_viz/output/html.py

### Layout Toggle

- [X] T061 [US3] Add layout dropdown/toggle to switch between hierarchical and force-directed in src/tfplan_viz/output/html.py
- [X] T062 [US3] Implement dynamic layout switching without page reload in src/tfplan_viz/output/html.py

**Checkpoint**: User Story 3 complete - filtering and search fully functional

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final improvements that affect multiple user stories

### Test Fixtures

- [X] T063 [P] Create Terraform test configuration in tests/fixtures/terraform/main.tf
- [X] T064 [P] Create mock-db module in tests/fixtures/terraform/modules/mock-db/main.tf
- [X] T065 Document fixture generation commands in tests/fixtures/README.md

### Documentation

- [X] T066 [P] Update pyproject.toml with complete metadata (description, authors, classifiers)
- [X] T067 [P] Create README.md with installation and usage instructions
- [X] T068 Validate all quickstart.md commands work correctly

### Code Quality

- [X] T069 [P] Run mypy type checking and fix any issues
- [X] T070 [P] Run ruff linting and fix any issues
- [X] T071 Verify all exit codes match CLI contract (0=success, 1=invalid input, 2=unsupported version, 3=write failure)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational phase completion
- **User Story 2 (Phase 4)**: Depends on Foundational phase completion (can run parallel to US1)
- **User Story 3 (Phase 5)**: Depends on User Story 2 completion (extends visualization)
- **Polish (Phase 6)**: Depends on all desired user stories being complete

### User Story Dependencies

| Story | Depends On | Can Run Parallel With |
|-------|------------|----------------------|
| US1 (CLI Summary) | Foundational | US2 |
| US2 (Visualization) | Foundational | US1 |
| US3 (Filter/Search) | US2 | None (extends US2) |

### Within Each User Story

- Core implementation before CLI integration
- CLI commands before error handling
- Story complete before moving to next priority

### Parallel Opportunities by Phase

**Phase 1 - Setup:**
```
T003: __init__.py        ─┐
T004: module __init__.py  ├─ All parallel
T005: JS libraries        │
T006: HTML template      ─┘
```

**Phase 2 - Foundational:**
```
T007: ChangeAction enum  ─┬─ Parallel
T008: ResourceMode enum  ─┘

T013: ResourceInstance   ─┬─ Parallel
T014: StateResource      ─┘

T016: GraphNode          ─┬─ Parallel
T017: GraphEdge          ─┘
```

**Phase 3 - US1 (after Foundational):**
```
T023-T025: CLI commands  ─ Sequential (same file)
T026-T028: Summary logic ─ Sequential (same file)
T029-T032: Error handling ─ Sequential (same file)
```

**Phase 4 - US2 (after Foundational, parallel to US1):**
```
T033-T037: CLI commands   ─ Sequential (same file as US1)
T038-T041: Graph building ─ Sequential (same file)
T042-T050: HTML generation ─ Sequential (same file)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1 (CLI Summary)
4. **STOP and VALIDATE**: Run `tfplan-viz summary` with test fixtures
5. Deploy/demo CLI summary capability

### Incremental Delivery

| Milestone | Stories | Deliverable |
|-----------|---------|-------------|
| MVP | US1 | CLI summary with text/JSON output |
| v0.2 | US1 + US2 | CLI summary + Interactive HTML visualization |
| v1.0 | US1 + US2 + US3 | Full feature set with filtering and search |

### Suggested Execution Order

For single developer:
1. Phase 1: Setup (T001-T006)
2. Phase 2: Foundational (T007-T022)
3. Phase 3: User Story 1 (T023-T032) → **Validate MVP**
4. Phase 4: User Story 2 (T033-T052) → **Validate visualization**
5. Phase 5: User Story 3 (T053-T062) → **Validate filtering**
6. Phase 6: Polish (T063-T071)

---

## Notes

- All models defined in data-model.md with Pydantic v2 syntax
- CLI contract defined in contracts/cli.md with exact exit codes and output formats
- JS libraries (Cytoscape.js, dagre) must be embedded - no CDN dependencies
- HTML output must be self-contained and work offline
- Support Terraform plan format versions 1.0, 1.1, 1.2 (state version 4)
- Performance target: 500-node graphs in <5 seconds
