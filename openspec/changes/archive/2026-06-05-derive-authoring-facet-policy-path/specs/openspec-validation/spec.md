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
- AND regression coverage MUST derive the canonical policy path from the dynamic facet policy loader
  rather than matching only the policy filename
