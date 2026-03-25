# Quality Specification

---

## Purpose

Quality gates, testing standards, and CI enforcement contracts for the monorepo.

---
## Requirements
### Requirement: Test Coverage Threshold

The test suite MUST maintain a minimum coverage percentage as defined in
`pyproject.toml` `[tool.coverage.report] fail_under`.

#### Scenario: Coverage regression

- GIVEN the current coverage is at or above the threshold
- WHEN a pull request reduces coverage below the threshold
- THEN the CI pipeline MUST fail

### Requirement: Pre-commit Gate

All committed files MUST pass the pre-commit hook chain before being accepted.

#### Scenario: Format violation

- GIVEN a Python file with trailing whitespace
- WHEN the developer runs `git commit`
- THEN the pre-commit hook rejects the commit
- AND the violation is reported with file and line number

### Requirement: Documentation Build

The Sphinx documentation site MUST build without errors.

#### Scenario: Broken cross-reference

- GIVEN a documentation file with an invalid internal link
- WHEN `sphinx-build` runs with `-W` (warnings as errors)
- THEN the build fails with a clear error message

### Requirement: Script Test Coverage Visibility

The repository MUST detect and report CI-used scripts under `scripts/checks/`
and `scripts/run/` that do not have a corresponding test under
`tests/unit/scripts/`.

#### Scenario: Untested gate script

- GIVEN a new script added to `scripts/checks/`
- WHEN the script inventory check runs
- THEN a warning is emitted if no matching test file exists

### Requirement: Pre-commit Uses a Safe File-Scoped Fast Path

The repository pre-commit hook MUST prefer explicit file-scoped execution only when staged files do not overlap unstaged working-tree edits.

#### Scenario: No staged or unstaged overlap

- GIVEN a commit with staged files that have no overlapping unstaged edits
- WHEN `.githooks/pre-commit` selects its execution mode
- THEN it MUST invoke the file-scoped fast path
- AND the hook reports that the fast path was used

#### Scenario: Overlap forces staged-index fallback

- GIVEN staged files that also have unstaged working-tree edits
- WHEN the pre-commit hook evaluates the target set
- THEN it MUST fall back to staged-index execution
- AND changed-file manifest synchronization remains correct after autofixes

#### Scenario: Windows argv limit forces staged-index fallback

- GIVEN staged files with no unstaged overlap
- AND the file-scoped pre-commit command would exceed the Windows process argv limit
- WHEN `.githooks/pre-commit` selects its execution mode
- THEN it MUST fall back to staged-index execution
- AND the hook reports that file-scoped mode was unsafe for the platform

### Requirement: Policy-Governed Helper Docstrings Stay Pydoclint-Compliant

Private helper functions in repository-governed modules MUST satisfy the active pydoclint contract when those modules are covered by policy lanes.

#### Scenario: Helper docstring misses required sections

- GIVEN a governed helper function without the required `Args` or `Returns` sections
- WHEN pydoclint runs in the policy lane
- THEN the violation MUST be reported
- AND the change MUST not be considered quality-complete until the docstring matches the lint contract

#### Scenario: Documentation-only compliance fix preserves behavior

- GIVEN a change that updates helper docstrings to satisfy pydoclint
- WHEN the runtime or unit tests execute after the edit
- THEN behavior MUST remain unchanged
- AND the quality lane passes without introducing new docstring violations

### Requirement: Changed-Only Hook Batches Respect Stable Package Boundaries

Changed-only Python hook execution MUST batch targets by a stable package boundary when it cannot safely run on exact file arguments alone.

#### Scenario: Hook run spans multiple package files

- GIVEN a changed-only hook invocation with Python files from multiple packages
- WHEN target batches are computed
- THEN the batcher MUST group the files by `packages/<name>` boundaries
- AND the hook runtime avoids oversized single-process analysis graphs

### Requirement: Artifact Path Defaults Use Shared Repository Contracts

Governed autonomy and opportunity workflows MUST use shared artifact-path defaults instead of ad hoc tracked literals.

#### Scenario: Policy inspects a migrated script

- GIVEN a script covered by the artifact-path defaults policy
- WHEN the policy gate scans its tracked defaults
- THEN the script MUST resolve artifact paths through the shared defaults contract
- AND tracked `var/artifacts/...` literals are reported as violations

### Requirement: Documentation Size Defaults Use the 800 or 1200 Contract

Repository documentation size governance MUST default to an 800-line soft threshold and a 1200-line hard threshold unless an explicit policy override applies.

#### Scenario: Policy loads default doc thresholds

- GIVEN the documentation size policy loads its tracked defaults
- WHEN no narrower override is configured
- THEN the soft threshold MUST resolve to 800 lines
- AND the hard threshold MUST resolve to 1200 lines

#### Scenario: Oversized docs still hit the hard cap

- GIVEN a documentation file that exceeds the hard threshold
- WHEN the doc size check runs
- THEN the check MUST still report a hard-limit violation
- AND the raised defaults do not remove the hard governance cap

### Requirement: Repo OpenSpec Validation Tracks Official Capability Semantics
Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability
contract and the repository's live sub-capability taxonomy, while permitting
repository-local capability boundary docs and structured routing metadata required by the
repository taxonomy policy.

#### Scenario: Proposal and delta folders stay in sync
- GIVEN an active change proposal lists new or modified capabilities
- WHEN `check_openspec_change_completeness` runs
- THEN each listed capability MUST have a matching delta spec folder when requirements change
- AND unexpected delta capability folders MUST fail the check

#### Scenario: Proposal routing metadata is present
- GIVEN an active change proposal lists new or modified capabilities
- WHEN `check_openspec_change_completeness` validates the proposal
- THEN each capability bullet MUST include `primary invariant=<...>` metadata
- AND each modified capability bullet MUST include `via=<sub-capability>` metadata

#### Scenario: Proposal `via=` label resolves to the live boundary registry
- GIVEN an active change proposal marks an existing capability as modified
- WHEN `check_openspec_change_completeness` validates the proposal
- THEN the proposal `via=` label MUST resolve to a live sub-capability listed in
  `openspec/specs/<capability>/design.md`
- AND unknown or stale `via=` labels MUST fail the change

#### Scenario: New capability requires design context
- GIVEN a proposal introduces a new top-level capability
- WHEN completeness validation runs
- THEN the change MUST include `design.md`
- AND missing design context MUST fail the check

#### Scenario: Boundary docs stay layout-compliant and structurally complete
- GIVEN a live capability has `openspec/specs/<capability>/design.md`
- WHEN `check_spec_deltas` validates OpenSpec layout
- THEN the file MUST be accepted as a valid boundary document only if it includes Role,
  Primary Invariant, Routing Question, Sub-capability Registry, Excludes, Promotion
  Guidance, and Merge Guidance sections
- AND `spec.md` remains the only normative requirements file

#### Scenario: Live sub-capability ownership is unique
- GIVEN live capability boundary docs declare sub-capabilities
- WHEN `check_spec_deltas` validates the live taxonomy
- THEN each sub-capability name MUST appear under exactly one live capability
- AND duplicate names across capabilities MUST fail validation

#### Scenario: Derived taxonomy overview stays synchronized
- GIVEN `openspec/specs/README.md` publishes a generated taxonomy overview block
- WHEN repo-local OpenSpec validation runs
- THEN the rendered block MUST match the live capability boundary docs exactly
- AND missing generation markers or stale rendered content MUST fail validation with a sync hint

### Requirement: Repo OpenSpec Delta Parsing Supports Rename Semantics

Repository OpenSpec delta validation MUST accept `## RENAMED Requirements` sections for name-only requirement changes.

#### Scenario: Renamed requirement delta is validated

- GIVEN a delta spec contains `## RENAMED Requirements`
- WHEN the validator reads the rename block
- THEN it MUST accept the delta layout
- AND the rename block MUST identify both the old and new requirement names

### Requirement: Opportunity Sync Full-Chain Verification

Opportunity sync pipelines MUST be validated through a full collect→score→select→sync→verify cycle before declaring run-mode operational readiness.

#### Scenario: Refactor and skill opportunity sync via control-plane

- GIVEN a restored gate baseline after P0 recovery
- WHEN the operator runs `sync_refactor_opportunity_tasks --work-provider control_plane --apply`
- THEN at least one opportunity MUST be successfully created in the control-plane
- AND the output artifact MUST report apply=True with failed_count=0

### Requirement: Multi-Agent Shared State Isolation

Multi-agent coordination MUST maintain claim isolation when multiple agents operate concurrently on the shared control-plane state.

#### Scenario: Dual-agent parallel claim and release

- GIVEN two agents with distinct AGENT_ID values
- WHEN both agents claim different tasks concurrently
- THEN the board MUST render each agent's claim independently
- AND releasing one agent's claim MUST NOT affect the other agent's claim

### Requirement: Live Workflow Guidance Stays Backend-Neutral

Tracked current-truth workflow guidance MUST not depend on vendor-specific OpenSpec bridge
roots or vendor-specific initialization commands.

#### Scenario: Live workflow docs reintroduce a vendor root

- GIVEN a tracked live workflow surface under `skills/`, `openspec/`, `docs/guides/`, or
  `README.md`
- WHEN a maintainer adds `.codex/`, `.claude/`, or another vendor root as a canonical
  workflow dependency
- THEN the backend-neutrality check MUST fail
- AND the violation MUST identify the file and marker

#### Scenario: Historical archives remain readable

- GIVEN archived changes or research notes contain older backend-specific references
- WHEN the neutrality check runs
- THEN those historical surfaces MUST remain outside the enforced live-guidance scope
- AND the check still protects current-truth workflow documents

### Requirement: Docker-Backed Hook Lanes Resolve Canonical Tools Env
Docker-backed git hook lanes MUST resolve the canonical repository tools env file before
any Docker Compose command needed to inspect, start, or execute the gate service.

#### Scenario: Local tools env overlay is available
- GIVEN `.config/env/tools/.env.tools.local` exists
- WHEN `pre-commit` or `pre-push` builds its Docker Compose command
- THEN the hook MUST pass that file as the compose env source
- AND the gate MUST use the tracked local overlay values for compose interpolation

#### Scenario: Tracked example defaults provide the fallback
- GIVEN `.config/env/tools/.env.tools.local` is absent
- AND `.config/env/tools/.env.tools.example` exists
- WHEN the hook builds its Docker Compose command
- THEN the hook MUST fall back to the tracked example env file
- AND contributors MUST NOT need to export tracked autonomy defaults into the process environment

#### Scenario: Compose subcommands reuse one resolved env source
- GIVEN a hook needs to run `docker compose ps`, `docker compose up`, and `docker compose exec`
- WHEN it builds those commands from the shared compose command helper
- THEN each command MUST use the same resolved canonical env file
- AND setup hints emitted by the hook MUST reference the same env-loading contract

### Requirement: Skill Interface Contract Stays Backend-Neutral
Quality gates MUST verify that tracked skill machine interfaces, registry entries, and
generated inventories use the backend-neutral canonical interface path.

#### Scenario: Registry or skill path reintroduces a backend-specific canonical filename
- GIVEN a tracked skill interface or registered machine-document path uses `agents/openai.yaml` or another backend-named canonical filename
- WHEN the backend-neutrality and machine-document checks run
- THEN validation MUST fail
- AND the failure MUST identify the offending skill path or registry entry

#### Scenario: Neutral skill interfaces remain machine-validated
- GIVEN a tracked skill publishes `skills/<skill>/agents/interface.yaml`
- WHEN machine-document schema, sidecar, and manifest checks run
- THEN the interface file and sidecar MUST validate successfully
- AND generated inventories MUST include the neutral path

### Requirement: OpenSpec Routing Signal Evidence
Repository OpenSpec evidence surfaces MUST derive routing-signal snapshots from live
capability boundary docs and tracked change metadata so maintainers can inspect route
coverage, hotspots, and no-history gaps without redefining taxonomy truth.

#### Scenario: Routing signal report derives live and historical inputs
- GIVEN the repository generates OpenSpec routing-signal evidence
- WHEN the generator evaluates live capability coverage
- THEN it MUST resolve live capabilities and sub-capabilities from
  `openspec/specs/<capability>/design.md`
- AND it MUST project active or archived route usage from tracked `proposal.md` capability
  metadata such as `via=<sub-capability>`
- AND missing historical usage MUST be represented as signal absence rather than fabricated
  ownership

#### Scenario: Historical aliases normalize archived route history
- GIVEN a live boundary doc publishes historical aliases for one canonical sub-capability
- WHEN an archived proposal uses one of those historical alias labels
- THEN routing-signal generation MUST normalize that archived entry to the canonical live
  sub-capability
- AND the report MUST preserve that alias normalization as derived evidence rather than as
  a second truth surface

#### Scenario: Routing signal evidence distinguishes coverage gaps
- GIVEN archived or active proposal history is incomplete
- WHEN routing-signal evidence is generated
- THEN entries with no `via=` metadata MUST be reported separately from unresolved alias
  labels
- AND maintainers MUST be able to distinguish pre-routing history gaps from true unused
  live sub-capabilities

#### Scenario: Routing signal evidence is published through canonical artifact surfaces
- GIVEN repo-local policy or probe flows publish OpenSpec evidence
- WHEN they include routing-signal output
- THEN they MUST write the machine-readable artifact beneath the canonical OpenSpec
  artifact root
- AND the artifact MUST distinguish live registry coverage from historical proposal usage
- AND low or zero historical counts MUST remain advisory evidence rather than an automatic
  validation failure
