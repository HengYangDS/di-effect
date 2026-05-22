# Delta for openspec-validation

---

## RENAMED Requirements

### Requirement: fast policy includes live-spec retention guard

- FROM: fast policy includes live-spec retention guard
- TO: fast policy includes live-spec scope and scenario guard

---

## MODIFIED Requirements

### Requirement: Repo OpenSpec Validation Tracks Direct Capability Semantics

Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability contract
and this repository's direct live capability model while permitting repo-local facet validation.

#### Scenario: Proposal and delta folders stay in sync

- GIVEN an active change proposal lists new or modified capabilities
- WHEN `check_openspec_change_completeness` runs
- THEN each listed capability MUST have a matching delta spec folder when requirements change
- AND unexpected delta capability folders MUST fail the check

#### Scenario: Modified capability routes directly by live capability name

- GIVEN an active change proposal modifies an existing capability
- WHEN `check_openspec_change_completeness` validates the proposal
- THEN the capability bullet MUST name a live capability directly
- AND the active proposal MUST NOT use retired `via=` metadata to resolve the owner

#### Scenario: New capability requires design context

- GIVEN a proposal introduces a new live capability
- WHEN completeness validation runs
- THEN the change MUST include `design.md`
- AND missing design context MUST fail the check

#### Scenario: Live and delta specs stay layout-compliant

- GIVEN a live capability spec or change delta spec is validated
- WHEN `check_spec_deltas` evaluates the file
- THEN the file MUST satisfy the official spec layout rules for purpose, requirements, and scenarios
- AND supporting docs such as `design.md` MUST remain optional rather than acting as normative
  routing registries

#### Scenario: fast policy includes live-spec scope and scenario guard

- GIVEN the fast policy governance slice is assembled
- WHEN OpenSpec validation checks are selected
- THEN the policy MUST include `di-effect repo openspec check live-spec-diff`
- AND the guard MUST share the same implementation used by archive closeout and promotion readiness
