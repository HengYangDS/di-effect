# Governance Specification

## Purpose

Repository governance contracts: spec-driven development workflow, document lifecycle,
and change-management rules that all contributors and agents must follow.

---

## Requirements

### Requirement: Spec-Driven Change Process

Every non-trivial change to the system MUST be captured as an OpenSpec change folder
before implementation begins.

#### Scenario: New feature proposal

- GIVEN a contributor with a feature idea
- WHEN the contributor runs `/opsx:propose <slug>`
- THEN a change folder is created under `openspec/changes/<slug>/`
- AND the folder contains at minimum `proposal.md`

#### Scenario: Change archival

- GIVEN a change with all tasks completed
- WHEN the contributor runs `/opsx:archive`
- THEN delta specs merge into `openspec/specs/<domain>/spec.md`
- AND the change folder moves to `openspec/changes/archive/<date-slug>/`

#### Scenario: Task status remains change-local until archive

- GIVEN a change folder under `openspec/changes/<slug>/`
- WHEN implementation progresses or completes
- THEN contributors update `tasks.md` checkboxes to reflect actual state
- AND the change remains active until `openspec archive <slug>` or `/opsx:archive` runs
- AND no custom status folders are introduced under `openspec/changes/` or `openspec/specs/`

### Requirement: Document Lifecycle

Every document under `docs/` MUST have a `Status` field and a `Last Updated` date.

#### Scenario: Stale document detection

- GIVEN a document whose `Last Updated` exceeds its `review_after` threshold
- WHEN the freshness check runs
- THEN the document is flagged as stale
- AND an issue is created for review

### Requirement: ADR Traceability

Architecture Decision Records MUST reside in `docs/adr/` with a sequential
numeric prefix and a descriptive slug.

#### Scenario: New decision record

- GIVEN an architectural decision that affects cross-cutting concerns
- WHEN the decision is documented
- THEN a file `DEC-NNNN-<slug>.md` is created in `docs/adr/`
- AND the decision references impacted specs and changes

### Requirement: Layered Collaboration Defaults

Human-authored collaboration defaults MUST resolve through the canonical layered order:
CLI explicit values, env override path, tracked repo override TOML, packaged pkgdata baseline,
and code invariants last.

#### Scenario: Repo override extends packaged baseline

- GIVEN a governed automation script with a pkgdata baseline profile
- WHEN the repository provides a tracked override TOML for that script
- THEN the override MUST merge on top of the baseline without introducing unknown keys
- AND contributors can audit the tracked collaboration defaults in one predictable repo location

#### Scenario: Local machine values stay outside git

- GIVEN a contributor needs local usernames, tokens, or machine-specific paths
- WHEN they customize runtime settings
- THEN those values MUST live in untracked local overlays such as `.local` or `.env.*.local`
- AND the tracked repo/profile contract remains machine-neutral

### Requirement: Layered Defaults Governance Gate

Every script registered for layered defaults MUST declare the canonical profile constants and load
them via the shared strict loader.

#### Scenario: Migrated script drifts back to inline defaults

- GIVEN a governed script registered in the layered defaults policy
- WHEN the script reintroduces `DEFAULT_*` collaboration constants or stops using the shared loader
- THEN the layered-defaults gate MUST fail
- AND the violation MUST identify the script and the broken contract

### Requirement: SSOT Naming Gate Scope

The `run_policy` document naming step MUST enforce naming rules only within the SSOT root configured for repository governance.

#### Scenario: Policy naming step runs against SSOT root

- GIVEN a policy execution that includes `check_doc_naming.py`
- WHEN `run_policy.py` builds the command arguments
- THEN it MUST pass `--root docs/ssot`
- AND the naming check MUST evaluate only the SSOT document surface

#### Scenario: Legacy docs outside SSOT do not block the SSOT naming lane

- GIVEN legacy documentation under `docs/` but outside `docs/ssot`
- WHEN the SSOT naming gate runs through `run_policy.py`
- THEN those files MUST remain outside the enforced scope
- AND the naming rule itself stays unchanged

### Requirement: Tracked Tool Defaults Resolve Through SSOT Env Sources

Tracked defaults for repository tool entrypoints MUST resolve through the canonical SSOT-backed env or default sources instead of duplicated inline literals.

#### Scenario: Tool entrypoint needs a tracked default

- GIVEN a script or tool entrypoint that requires a tracked collaboration default
- WHEN it resolves that value at runtime
- THEN it MUST load the value through the repository's SSOT-backed env or default helpers
- AND duplicated inline tracked literals MUST not be the source of truth

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the runbook surface.

#### Scenario: CLI inventory sync refreshes generated output

- GIVEN a runbook document with an explicit generated inventory block
- WHEN the CLI inventory sync command runs
- THEN it MUST rewrite only the generated block contents
- AND authored content outside that boundary MUST remain unchanged
