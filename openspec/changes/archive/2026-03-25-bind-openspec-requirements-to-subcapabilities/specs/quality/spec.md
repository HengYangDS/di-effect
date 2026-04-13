# Delta for Quality

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Repo OpenSpec Validation Tracks Official Capability Semantics

Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability contract and the repository's live sub-capability taxonomy, while permitting repository-local capability boundary docs and structured routing metadata required by the repository taxonomy policy. Validation MUST also require every live requirement block and every added or modified delta requirement block to declare exactly one canonical `Sub-capability` label that resolves to the live boundary registry for the same parent capability.

- Sub-capability: `openspec-validation`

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
- THEN the proposal `via=` label MUST resolve to a live sub-capability listed in `openspec/specs/<capability>/design.md`
- AND unknown or stale `via=` labels MUST fail the change

#### Scenario: New capability requires design context

- GIVEN a proposal introduces a new top-level capability
- WHEN completeness validation runs
- THEN the change MUST include `design.md`
- AND missing design context MUST fail the check

#### Scenario: Boundary docs stay layout-compliant and structurally complete

- GIVEN a live capability has `openspec/specs/<capability>/design.md`
- WHEN `check_spec_deltas` validates OpenSpec layout
- THEN the file MUST be accepted as a valid boundary document only if it includes Role, Primary Invariant, Routing Question, Sub-capability Registry, Excludes, Promotion Guidance, and Merge Guidance sections
- AND `spec.md` remains the only normative requirements file

#### Scenario: Live requirement ownership metadata is complete

- GIVEN a live capability requirement under `openspec/specs/<capability>/spec.md`
- WHEN `check_spec_deltas` validates current truth
- THEN the requirement block MUST include exactly one `Sub-capability` metadata line
- AND the label MUST resolve to a canonical sub-capability owned by that same capability

#### Scenario: Delta requirement ownership metadata is complete

- GIVEN an active change adds or modifies a requirement under `openspec/changes/<slug>/specs/<capability>/spec.md`
- WHEN `check_spec_deltas` validates the delta file
- THEN each added or modified requirement block MUST include exactly one `Sub-capability` metadata line
- AND missing, duplicate, or foreign-owner labels MUST fail validation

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
