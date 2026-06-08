# Architecture Modeling Specification

---

## Purpose

Architecture model ownership and modeling-tool truth surfaces.

---

## Requirements

### Requirement: Architecture Modeling

The system SHALL treat the repo-wide ontology control plane as the canonical architecture source and
SHALL use LikeC4 with Mermaid export as a derived rendering surface rather than as the sole
architecture truth.

#### Scenario: Derived architecture render is generated from canonical ontology

- GIVEN canonical repo-ontology inputs under
  [`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta/) and capability-local truth
  surfaces
- WHEN maintainers render architecture views
- THEN the renderer MUST consume those canonical inputs or a compiled view derived from them
- AND the produced LikeC4 or Mermaid artifacts MUST remain derived outputs

#### Scenario: Rendered model drift does not override ontology truth

- GIVEN a LikeC4 model or exported Mermaid file drifts from the canonical repo ontology
- WHEN validation compares the sources
- THEN the ontology control plane MUST remain authoritative
- AND maintainers MUST regenerate or correct the rendered model instead of promoting the drifted
  file to truth

### Requirement: Architecture Graph Workflow Emits Stable CI Diagnostics

The architecture graph workflow MUST call owned graph-tool command runtimes through their canonical
argument-shape contract, MUST persist a structured architecture summary for skipped and failed graph
steps, and MUST keep third-party analyzer chatter below warning level while preserving warnings and
errors.

#### Scenario: pyan and pyreverse receive canonical output format arguments

- GIVEN the architecture graph workflow reaches the pyan or pyreverse step
- WHEN it constructs the runtime namespace for that step
- THEN it MUST pass `output_format` rather than a legacy `format` field
- AND the recorded summary command MUST include the effective `--format` value

#### Scenario: graph-step exceptions still produce a summary artifact

- GIVEN an architecture graph step raises a supported execution or argument-shape exception
- WHEN the workflow records the failed step
- THEN it MUST append a failed step with `exit_code` and `error`
- AND it MUST write `var/reports/architecture/graph-summary.json`
- AND it MUST stop unless `--continue-on-error` is active

#### Scenario: pyan info logs do not flood CI output

- GIVEN repository logging is configured to show INFO records
- WHEN the pyan runtime invokes the third-party call-graph analyzer
- THEN pyan INFO and DEBUG analyzer records MUST be suppressed for that invocation
- AND pyan WARNING and ERROR records MUST remain visible

#### Scenario: pyan handles Python 3.12 generic type-parameter scopes

- GIVEN the architecture graph workflow analyzes Python 3.12 generic classes with pyan
- WHEN the stdlib symbol table exposes PEP 695 type-parameter scopes as duplicate class segments
- THEN the pyan adapter MUST project those scopes to the function namespace form pyan expects
- AND full architecture graph generation MUST complete without skipping pyan

#### Scenario: changed-only skip is not the only graph-workflow proof

- GIVEN a change modifies architecture graph orchestration or graph-tool runtime behavior
- WHEN local validation runs before closeout
- THEN maintainers MUST run full architecture graph generation, not only changed-only skip evidence
- AND local CI emulation MAY supplement that proof by validating the hosted job envelope

### Requirement: Pyan Inner Scope Compatibility Tracks Supported Analyzer Releases

Architecture graph generation MUST preserve third-party pyan inner-scope context-manager state and
body-visible namespace state when the repo-owned compatibility adapter replaces pyan enter behavior
for supported analyzer releases.

#### Scenario: pyan 2.6 inner namespace state is preserved

- GIVEN hosted CI installs the locked pyan analyzer release
- AND that release stores the active inner namespace during `ExecuteInInnerScope.__enter__`
- WHEN the repo-owned adapter enters a known inner scope and delegates exit handling back to pyan
- THEN the adapter MUST expose the same inner namespace attribute expected by pyan `__exit__`
- AND architecture graph generation MUST complete without skipping the pyan backend

#### Scenario: skipped unknown inner scopes expose a fallback namespace

- GIVEN hosted CI installs a pyan analyzer release that reads the context manager namespace inside
  the `with` body
- AND the repo-owned adapter intentionally skips an unknown inner scope shape
- WHEN pyan continues analyzing the body under the outer namespace
- THEN the adapter MUST expose a fallback namespace and node that exist in the current analyzer
  scope
- AND it MUST NOT delegate skipped scopes back to pyan `__exit__`

### Requirement: Terminal Architecture Blueprint Is Compact Authority

The architecture model MUST treat the canonical terminal architecture blueprint as the compact
current-vs-target authority for repo-wide architecture decisions. The expanded dual-rail terminal
blueprint remains the detailed rationale and design-prep absorption reference, but future
architecture slices MUST start from the compact authority before adding framework, package topology,
runtime substrate, data platform, native hot-path, or agentic-surface work.

#### Scenario: terminal architecture decisions start from compact authority

- GIVEN maintainers or agents plan repo-wide architecture work
- WHEN the work affects framework admission, IR taxonomy, DI-Effect style convergence, package
  topology, dual-rail scope, data-platform target, hot-path carrier selection, or agentic surfaces
- THEN the plan MUST reference the compact terminal architecture blueprint as the first authority
- AND it MAY reference the expanded dual-rail terminal blueprint for rationale and absorption detail

#### Scenario: target design remains separate from current support

- GIVEN the compact terminal architecture blueprint selects a target framework, runtime, carrier,
  package role, or data-platform capability
- WHEN docs, specs, CLI output, or implementation plans describe current repository support
- THEN they MUST distinguish current implementation, active program, target architecture, quarry
  evidence, and inference
- AND target architecture selections MUST NOT be presented as implemented support until tracked
  code, proof, evidence, and closeout exist

#### Scenario: design-prep absorption does not resurrect retired worktrees

- GIVEN a future change uses retained design-prep terminal material
- WHEN that material enters current repository authority
- THEN it MUST enter through a named OpenSpec change, code or docs update, proof evidence, and local
  closeout
- AND maintainers MUST NOT bulk merge, resurrect, or recreate the retired design-prep branch or
  worktree as an implementation source
