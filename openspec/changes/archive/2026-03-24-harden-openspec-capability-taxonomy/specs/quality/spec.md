# Delta for Quality

---

## ADDED Requirements

### Requirement: Repo OpenSpec Validation Tracks Official Capability Semantics

Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability contract while permitting repository-local capability boundary docs.

#### Scenario: Proposal and delta folders stay in sync

- GIVEN an active change proposal lists new or modified capabilities
- WHEN `check_openspec_change_completeness` runs
- THEN each listed capability MUST have a matching delta spec folder when requirements change
- AND unexpected delta capability folders MUST fail the check

#### Scenario: New capability requires design context

- GIVEN a proposal introduces a new top-level capability
- WHEN completeness validation runs
- THEN the change MUST include `design.md`
- AND missing design context MUST fail the check

#### Scenario: Boundary docs stay layout-compliant

- GIVEN a live capability has `openspec/specs/<capability>/design.md`
- WHEN `check_spec_deltas` validates OpenSpec layout
- THEN the file MUST be accepted as a valid boundary document
- AND `spec.md` remains the only normative requirements file

### Requirement: Repo OpenSpec Delta Parsing Supports Rename Semantics

Repository OpenSpec delta validation MUST accept `## RENAMED Requirements` sections for name-only requirement changes.

#### Scenario: Renamed requirement delta is validated

- GIVEN a delta spec contains `## RENAMED Requirements`
- WHEN the validator reads the rename block
- THEN it MUST accept the delta layout
- AND the rename block MUST identify both the old and new requirement names
