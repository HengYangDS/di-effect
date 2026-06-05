# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: Proposal Dynamic Facet Metadata Is Validated

Repository OpenSpec validation MUST treat proposal dynamic facet metadata as repo-local routing
context, validating declared facets against the tracked facet registry and enforcing active proposal
coverage policy without changing direct capability ownership semantics.

#### Scenario: schema and project config instructions present active facet coverage

- GIVEN the project OpenSpec configuration, custom schema instructions, or capability taxonomy
  routing guidance describe proposal capability metadata
- WHEN those instructions mention dynamic facets
- THEN they MUST describe active facet coverage as mandatory proposal metadata
- AND they MUST reference the tracked dynamic facet coverage policy
- AND they MUST list each required coverage axis and each accepted authority coverage axis from that
  policy so contributors see the full set of valid coverage choices
- AND they MUST describe authority coverage as an at-least-one axis group rather than as an
  exact-one axis requirement
