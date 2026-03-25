# Governance Specification

---

## Purpose

Repository governance contracts: spec-driven development workflow, document lifecycle,
and change-management rules that all contributors and agents must follow.

---
## Requirements
### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec change folder before implementation begins, and accepted current truth MUST remain at `openspec/specs/<capability>/spec.md`.

#### Scenario: New feature proposal

- GIVEN a contributor with a feature idea
- WHEN the contributor runs `/opsx:propose <slug>`
- THEN a change folder is created under `openspec/changes/<slug>/`
- AND the folder contains at minimum `proposal.md`

#### Scenario: Change archival

- GIVEN a change with all tasks completed
- WHEN the contributor runs `/opsx:archive`
- THEN delta specs merge into `openspec/specs/<capability>/spec.md`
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

### Requirement: Capability Taxonomy Governance
The repository OpenSpec taxonomy MUST remain MECE under dynamic change load by routing
each live requirement to exactly one primary sub-capability and exactly one parent
current-truth capability, publishing the live sub-capability registry in each capability
boundary doc, deriving any published taxonomy overview and routing-signal evidence from
those live boundary docs plus tracked change metadata, validating proposal `via=` labels
against that live registry, and using explicit split or merge scorecards before capability
topology changes.

#### Scenario: Requirement is routed by primary invariant
- GIVEN a proposed or modified live requirement
- WHEN a contributor classifies that requirement
- THEN they assign it to exactly one primary sub-capability and one parent capability
- AND any cross-capability effects are recorded as secondary impacts rather than duplicate
  live owners

#### Scenario: Active proposal records routing metadata
- GIVEN an active change proposal lists a new or modified capability
- WHEN the capability bullet is authored
- THEN it MUST include `primary invariant=<...>` metadata
- AND each modified capability bullet MUST include `via=<sub-capability>` metadata

#### Scenario: Modified capability routes through a live registry entry
- GIVEN an active proposal modifies an existing capability
- WHEN the proposal sets `via=<sub-capability>`
- THEN that label MUST resolve to a sub-capability listed in the live
  `openspec/specs/<capability>/design.md` boundary doc
- AND stale or invented `via=` labels MUST fail repo-local validation

#### Scenario: Published taxonomy overview is derived from live boundary docs
- GIVEN the repository publishes a human-readable OpenSpec taxonomy overview such as
  `openspec/specs/README.md`
- WHEN that overview lists live capabilities, invariants, routing questions, or
  sub-capability ownership
- THEN the published overview MUST be derived from the live
  `openspec/specs/<capability>/design.md` boundary docs
- AND maintainers MUST NOT hand-maintain a second tracked taxonomy registry or capability
  map as independent truth

#### Scenario: Routing-signal evidence remains derived and advisory
- GIVEN maintainers inspect route coverage, hotspots, or no-history gaps for live
  sub-capabilities
- WHEN the repository generates routing-signal evidence from active or archived changes
- THEN live ownership MUST still be resolved from `openspec/specs/<capability>/design.md`
- AND historical usage MUST be projected from tracked proposal routing metadata rather than
  a second manual registry
- AND the generated signal output MUST remain advisory evidence rather than a second live
  taxonomy truth surface

#### Scenario: Work spans multiple independent primary invariants
- GIVEN a proposed work item changes requirements with more than one independent primary invariant
- WHEN those requirements are classified
- THEN the work MUST be split into separate changes or separately classified change units
  before implementation
- AND the proposal MUST NOT collapse the work into one ambiguous owner

#### Scenario: New top-level capability is introduced
- GIVEN a contributor proposes a new top-level capability
- WHEN the proposal is authored
- THEN the proposal MUST list that capability under `### New Capabilities`
- AND the change MUST include both `specs/<capability>/spec.md` and `design.md`
- AND promotion evidence MUST show an independent invariant, proof surface, and cadence or
  owner

#### Scenario: Live sub-capability ownership stays globally unique
- GIVEN live capability boundary docs publish sub-capability registries
- WHEN the repository validates the live taxonomy
- THEN each sub-capability name MUST belong to exactly one live top-level capability
- AND duplicate ownership across live boundary docs MUST fail validation

### Requirement: Official OpenSpec Surfaces Remain Primary

Repository OpenSpec automation MUST treat the official OpenSpec CLI and tracked shared
workflow skills as the semantic source of truth, while repository-local checks may add
policy validation, compatibility rules, or legacy-layout normalization without redefining
artifact lifecycle or folder semantics.

#### Scenario: Official authoring surfaces are used first

- GIVEN a maintainer or agent needs artifact status or authoring instructions for a change
- WHEN they operate the OpenSpec workflow
- THEN they MUST use official surfaces such as `openspec status --change <slug> --json`,
  `openspec instructions <artifact> --change <slug> --json`, `openspec validate`, and
  `openspec archive`
- AND repo templates, tracked skills, or guidance extend rather than replace those commands

#### Scenario: Agent backend integration stays optional

- GIVEN the repository is used from Codex, Claude, or another agent backend
- WHEN maintainers inspect the tracked workflow contract
- THEN canonical repository guidance MUST live under `openspec/` and `skills/`
- AND no vendor-specific root directory such as `.codex/` or `.claude/` is required as
  repository source of truth

#### Scenario: Repo-local OpenSpec checks stay additive

- GIVEN a repo-local OpenSpec check or archive normalizer runs
- WHEN it evaluates a change or archive folder
- THEN it MUST validate repo-specific policy, compatibility, or legacy cleanup only
- AND it MUST NOT redefine active or archived semantics or invent alternate capability
  locations

#### Scenario: Archived capability label conflicts with live taxonomy

- GIVEN an archived change contains a capability label not present in `openspec/specs/`
- WHEN taxonomy questions arise during maintenance
- THEN `openspec/specs/` MUST remain the source of truth for the live taxonomy
- AND the archived label is treated as historical evidence only

### Requirement: Tracked Skill Interface Truth Stays Vendor-Neutral
Repository workflow guidance MUST treat backend-neutral skill machine interfaces under
`skills/` as canonical truth and MUST NOT require backend-named machine docs as tracked
truth.

#### Scenario: Repo-owned skill truth stays neutral
- GIVEN a tracked skill is checked into the repository
- WHEN maintainers inspect its canonical machine document
- THEN repository truth MUST use a vendor-neutral path such as `skills/<skill>/agents/interface.yaml`
- AND backend-named files such as `openai.yaml` MUST NOT be required as canonical tracked truth

#### Scenario: Official and repo-local boundaries stay intact
- GIVEN OpenSpec and tracked skills are used together to guide change workflows
- WHEN a backend-specific host consumes repository guidance
- THEN official OpenSpec CLI semantics MUST remain primary
- AND the host MUST consume the shared neutral skill interface instead of redefining repository truth

