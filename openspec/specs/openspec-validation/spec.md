# Openspec Validation Specification

______________________________________________________________________

## Purpose

Repo-local OpenSpec validation, delta parsing, taxonomy overview sync, and routing evidence rules.

______________________________________________________________________

## Requirements

### Requirement: Repo OpenSpec Validation Tracks Direct Capability Semantics

Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability contract and this repository's direct live capability model while permitting repo-local facet validation and backward-compatible interpretation of archived legacy route history.

#### Scenario: Proposal and delta folders stay in sync

- GIVEN an active change proposal lists new or modified capabilities
- WHEN `check_openspec_change_completeness` runs
- THEN each listed capability MUST have a matching delta spec folder when requirements change
- AND unexpected delta capability folders MUST fail the check

#### Scenario: Modified capability routes directly by live capability name

- GIVEN an active change proposal modifies an existing capability
- WHEN `check_openspec_change_completeness` validates the proposal
- THEN the capability bullet MUST name a live capability directly
- AND the active proposal MUST NOT require legacy `via=` metadata to resolve the owner

#### Scenario: New capability requires design context

- GIVEN a proposal introduces a new live capability
- WHEN completeness validation runs
- THEN the change MUST include `design.md`
- AND missing design context MUST fail the check

#### Scenario: Live and delta specs stay layout-compliant

- GIVEN a live capability spec or change delta spec is validated
- WHEN `check_spec_deltas` evaluates the file
- THEN the file MUST satisfy the official spec layout rules for purpose, requirements, and scenarios
- AND supporting docs such as `design.md` MUST remain optional rather than acting as normative routing registries

### Requirement: Proposal Dynamic Facet Metadata Is Validated

Repository OpenSpec validation MUST treat optional proposal dynamic facet metadata as repo-local routing context, validating it against the tracked facet registry without changing direct capability ownership semantics.

#### Scenario: Valid facet metadata passes

- GIVEN an active change proposal includes one or more `facet:<axis>=<value>` metadata entries on a capability bullet
- WHEN repository OpenSpec validation evaluates the proposal
- THEN every declared axis and value MUST resolve through the tracked dynamic facet registry
- AND the proposal remains valid when the facet metadata is consistent with the registry

#### Scenario: Unknown facet axis or value fails validation

- GIVEN an active change proposal includes a facet axis or value that is not present in the tracked registry
- WHEN repository OpenSpec validation evaluates the proposal
- THEN the change MUST fail validation
- AND the failure output MUST identify the unknown facet axis or value

### Requirement: Capability Registry And Taxonomy Projection Stay Consistent

Repository OpenSpec validation MUST fail when capability-local profiles, live capability
specs, and generated taxonomy projections drift from one another.

#### Scenario: Live specs and capability profiles diverge

- GIVEN a live capability spec is added, removed, or renamed
- WHEN the sibling `capability.toml` file is missing, duplicated, or stale
- THEN repository validation MUST fail
- AND the failure MUST identify the missing or stale capability profile

#### Scenario: Capability owner tuples remain unique

- GIVEN capability-local profiles declare family and owner tuple metadata
- WHEN repository validation checks the live topology
- THEN each live capability MUST resolve to a unique
  `family + owner_object + primary_invariant` tuple
- AND duplicated tuples MUST fail validation

#### Scenario: Capability profile facet hints resolve through the tracked facet registry

- GIVEN a capability-local profile declares decision axes or recommended facet values
- WHEN repository validation checks that profile
- THEN each declared axis and value MUST resolve through the tracked dynamic facet
  registry
- AND unknown axes or values MUST fail validation

#### Scenario: Generated taxonomy projection matches capability-local profiles

- GIVEN the repository publishes a generated taxonomy overview block in
  [`openspec/specs/README.md`](../README.md)
- WHEN repo-local OpenSpec validation runs
- THEN the rendered block MUST match the aggregated live capability specs and capability
  profiles exactly
- AND stale projection content MUST fail validation with a synchronization hint

### Requirement: Historical Alias Normalization Stays Explicit

Routing and reporting helpers MUST only normalize archived capability history through
aliases that are explicitly declared in capability-local profiles.

#### Scenario: Archived history uses a declared alias

- GIVEN an archived change references a historical capability alias
- WHEN routing signals normalize that entry
- THEN the alias MUST resolve through the tracked capability-local profile metadata
- AND the normalized live capability MUST be reported explicitly

#### Scenario: Undeclared alias remains unresolved

- GIVEN an archived change references a capability label that is neither live nor
  declared as an alias
- WHEN routing signals inspect that entry
- THEN the entry MUST remain unresolved
- AND the report MUST surface the unresolved label instead of silently guessing

### Requirement: Derived Taxonomy Overview Stays Synchronized

The published OpenSpec taxonomy overview MUST be derived from the live capability specs rather than from a second hand-maintained routing registry.

#### Scenario: Generated capability overview matches live specs

- GIVEN [`openspec/specs/README.md`](../README.md) publishes a generated taxonomy overview block
- WHEN repo-local OpenSpec validation runs
- THEN the rendered block MUST match the live capability specs exactly
- AND missing generation markers or stale rendered content MUST fail validation with a sync hint

### Requirement: Repo OpenSpec Delta Parsing Supports Rename Semantics

Repository OpenSpec delta validation MUST accept `## RENAMED Requirements` sections for name-only requirement changes.

#### Scenario: Renamed requirement delta is validated

- GIVEN a delta spec contains `## RENAMED Requirements`
- WHEN the validator reads the rename block
- THEN it MUST accept the delta layout
- AND the rename block MUST identify both the old and new requirement names

### Requirement: OpenSpec Routing Signal Evidence

Repository OpenSpec evidence surfaces MUST derive routing-signal snapshots from live capability specs and tracked change metadata so maintainers can inspect route coverage, hotspots, metadata gaps, and historical legacy normalization without redefining taxonomy truth.

#### Scenario: Routing signal report derives live and historical inputs

- GIVEN the repository generates OpenSpec routing-signal evidence
- WHEN the generator evaluates live capability coverage
- THEN it MUST resolve live capabilities from `openspec/specs/<capability>/spec.md`
- AND it MUST project active or archived route usage from tracked `proposal.md` capability metadata
- AND missing historical usage MUST be represented as signal absence rather than fabricated ownership

#### Scenario: Archived legacy `via=` metadata can normalize historical route history

- GIVEN an archived proposal uses grouped capability routing plus legacy `via=` metadata
- WHEN routing-signal generation evaluates proposal history
- THEN the generator MAY normalize the historical entry through the `via=` value when that value matches a current live capability
- AND the report MUST preserve that normalization as derived evidence rather than as live truth

#### Scenario: Routing signal evidence distinguishes metadata gaps

- GIVEN archived or active proposal history is incomplete
- WHEN routing-signal evidence is generated
- THEN entries with no `change=` metadata MUST be reported separately from unresolved route entries
- AND maintainers MUST be able to distinguish metadata gaps from truly unused live capabilities

### Requirement: Historical Route Normalization Policy Stays Explicit

Routing and reporting helpers MUST interpret archived legacy capability and facet metadata only through the tracked history-normalization policy.

#### Scenario: Tracked historical normalization can map archived capability routes

- GIVEN an archived proposal uses a legacy capability label or legacy `via=` token that has a tracked one-to-one normalization rule
- WHEN routing signals evaluate that history
- THEN the report MUST normalize the archived entry to the declared live capability
- AND the report MUST preserve that the entry was historically normalized rather than directly authored against the live capability

#### Scenario: Historical normalization can classify ambiguous or demo-only routes

- GIVEN archived history uses a legacy umbrella bucket or demo-only capability name
- WHEN the tracked policy evaluates that history
- THEN the report MUST classify the entry explicitly as ambiguous-historical or out-of-taxonomy
- AND the report MUST NOT guess a direct live owner

### Requirement: Historical Facet Drift Stays Visible

Repository OpenSpec routing evidence MUST normalize known archived facet drift explicitly and exclude invalid archived facet metadata from valid facet coverage.

#### Scenario: Known archived facet drift normalizes through tracked rules

- GIVEN an archived proposal uses a legacy facet axis or value such as execution encoded as surface or mode
- WHEN routing-signal evidence evaluates the archived metadata
- THEN the repository MUST normalize that archived metadata only through the tracked history-normalization policy
- AND valid normalized facet values MAY contribute to current facet coverage

#### Scenario: Untranslatable archived facet metadata stays visible

- GIVEN archived facet metadata cannot be translated into the current tracked facet registry
- WHEN routing-signal evidence evaluates that entry
- THEN the invalid facet metadata MUST be reported separately
- AND the invalid values MUST NOT be counted as valid live facet coverage

### Requirement: Proposal Capability Contract Diagnostics Stay Consistent

Repo-local OpenSpec validation and routing consumers MUST interpret active proposal
capability sections through the same contract rules so direct-capability diagnostics stay
consistent without changing live capability ownership semantics.

#### Scenario: Missing section or malformed capability bullet is reported consistently

- GIVEN an active `proposal.md` omits a required capability section or contains a malformed
  capability bullet
- WHEN repo-local OpenSpec validation reads the proposal contract
- THEN the proposal MUST fail validation
- AND the failure output MUST identify the missing section or malformed bullet using the
  shared proposal contract rules

#### Scenario: Metadata and facet diagnostics survive shared proposal parsing

- GIVEN an active proposal bullet is parsed successfully but lacks required metadata or uses
  invalid dynamic facet values
- WHEN repo-local OpenSpec validation evaluates the parsed contract
- THEN the change MUST fail validation
- AND the failure output MUST preserve both metadata and dynamic-facet diagnostics for that
  capability

#### Scenario: Dynamic facet policy load failure does not erase parsed capability coverage

- GIVEN repo-local OpenSpec validation can parse proposal capability bullets but the tracked
  dynamic facet policy is invalid
- WHEN the shared proposal contract is read
- THEN the parsed capability entries MUST remain available to downstream validation consumers
- AND the contract MUST surface the facet-policy failure explicitly instead of silently
  dropping proposal coverage

### Requirement: Workspace Consistency Diagnostics Distinguish Invalid And Transitional States

Repo-local OpenSpec completeness reporting MUST fail impossible active/archive steady states while
explaining valid post-archive workspace transitions without redefining official CLI lifecycle
semantics.

#### Scenario: Duplicate active and archived change slugs fail validation

- GIVEN one change slug resolves under both `openspec/changes/<slug>/` and
  `openspec/changes/archive/<date-slug>/`
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST fail
- AND the failure MUST identify the duplicate slug and both lifecycle locations

#### Scenario: Post-archive empty workspaces explain pending lifecycle mutations

- GIVEN no active change directories remain under [`openspec/changes/`](../../../README.md)
- AND the current workspace still has pending lifecycle mutations under
  [`openspec/changes/`](../../../README.md)
- WHEN `check_openspec_change_completeness` runs
- THEN the check MUST explain that official `openspec list` reflects post-archive state before
  commit
- AND it MUST NOT fail solely because those lifecycle mutations are still pending in the workspace

#### Scenario: Fileless active change shells are removable residue

- GIVEN the current checkout contains `openspec/changes/<slug>/` directories with no files
- WHEN repo-local workspace residue cleanup runs
- THEN it MUST report each fileless change shell path
- AND `--apply` MAY remove only the fileless shell directories from the current checkout
- AND file-backed active changes MUST remain untouched
