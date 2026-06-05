# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: Proposal Dynamic Facet Metadata Is Validated

Repository OpenSpec validation MUST treat proposal dynamic facet metadata as repo-local routing
context, validating declared facets against the tracked facet registry and enforcing active proposal
coverage policy without changing direct capability ownership semantics.

#### Scenario: schema and project config instructions present active facet coverage

- GIVEN the project OpenSpec configuration or custom schema instructions describe proposal
  capability metadata
- WHEN those instructions mention dynamic facets
- THEN they MUST describe active facet coverage as mandatory proposal metadata
- AND they MUST reference the tracked dynamic facet coverage policy
