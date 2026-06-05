# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: Repo OpenSpec Validation Tracks Direct Capability Semantics

Repository OpenSpec validation gates MUST enforce the official proposal-to-spec capability contract
and this repository's direct live capability model while enforcing repo-local facet validation and
active facet coverage policy.

#### Scenario: active facet coverage belongs to repo-local validation

- GIVEN an active change proposal lists new or modified capabilities
- WHEN `check_openspec_change_completeness` runs
- THEN direct capability routing MUST remain validated
- AND active facet coverage policy MUST remain enforced as repo-local validation

### Requirement: Proposal Dynamic Facet Metadata Is Validated

Repository OpenSpec validation MUST treat proposal dynamic facet metadata as repo-local routing
context, validating declared facets against the tracked facet registry and enforcing active proposal
coverage policy without changing direct capability ownership semantics.

#### Scenario: authoring guidance presents active facet coverage as mandatory

- GIVEN repository authoring guidance or proposal templates describe active proposal capability
  bullets
- WHEN the guidance names dynamic facet metadata
- THEN it MUST describe active facet coverage as mandatory
- AND it MUST point contributors to the tracked dynamic facet coverage policy instead of defining a
  proposal-specific policy
