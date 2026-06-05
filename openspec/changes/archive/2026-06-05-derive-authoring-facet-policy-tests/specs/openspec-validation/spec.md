# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: Proposal Dynamic Facet Metadata Is Validated

Repository OpenSpec validation MUST treat proposal dynamic facet metadata as repo-local routing
context, validating declared facets against the tracked facet registry and enforcing active proposal
coverage policy without changing direct capability ownership semantics.

#### Scenario: authoring guidance presents active facet coverage as mandatory

- GIVEN repository authoring guidance, proposal templates, or the capability taxonomy routing README
  describe active proposal capability bullets
- WHEN the guidance names dynamic facet metadata
- THEN it MUST describe active facet coverage as mandatory
- AND it MUST point contributors to the tracked dynamic facet coverage policy instead of defining a
  proposal-specific policy
- AND regression coverage MUST derive required axis tokens and accepted authority coverage tokens
  from that tracked policy rather than duplicating them as test-local constants

#### Scenario: schema and project config instructions present active facet coverage

- GIVEN the project OpenSpec configuration, custom schema instructions, or capability taxonomy
  routing guidance describe proposal capability metadata
- WHEN those instructions mention dynamic facets
- THEN they MUST describe active facet coverage as mandatory proposal metadata
- AND they MUST reference the tracked dynamic facet coverage policy
- AND they MUST list each required coverage axis and each accepted authority coverage axis from that
  policy so contributors see the full set of valid coverage choices
