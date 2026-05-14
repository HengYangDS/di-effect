# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Decision Record Family Governance

ADR and DEC decision-record families MUST use one shared family contract for governed layout,
generated artifact placement, and quality-gate coverage.

#### Scenario: ADR and DEC expose matching family surfaces

- GIVEN ADR and DEC primary record families under `docs/`
- WHEN `di-effect docs check quality decision-family-symmetry` validates the repository
- THEN each family MUST declare a landing README, accepted directory, archive directory, template
  directory, generated index, dependency map, and implementation link registry
- AND each family MUST use the same canonical decision frontmatter schema
- AND family-local report directories such as `docs/adr/reports` MUST fail the gate

#### Scenario: decision artifacts refresh through the decision command surface

- GIVEN ADR or DEC primary records have changed
- WHEN a maintainer runs `di-effect docs decision refresh`
- THEN generated ADR/DEC indexes and dependency maps MUST synchronize from the shared family
  contract
- AND `di-effect docs decision refresh --check` MUST validate the same generated artifacts without
  rewriting files
