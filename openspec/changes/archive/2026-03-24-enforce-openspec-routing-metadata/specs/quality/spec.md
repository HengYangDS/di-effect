# Delta for Quality

---

## MODIFIED Requirements

### Requirement: Repo OpenSpec Validation Tracks Official Capability Semantics

Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability
contract while permitting repository-local capability boundary docs and structured routing
metadata required by the repository taxonomy policy.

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
