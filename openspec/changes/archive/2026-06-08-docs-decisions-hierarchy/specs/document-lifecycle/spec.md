# Delta for document-lifecycle

---

## MODIFIED Requirements

### Requirement: ADR Traceability

Architecture Decision Records MUST reside in
[`docs/decisions/adr/`](../../../docs/decisions/adr/README.md) with a sequential numeric prefix and
a descriptive slug.

#### Scenario: New decision record

- GIVEN an architectural decision that affects cross-cutting concerns
- WHEN the decision is documented
- THEN a file `adr-NNN-<slug>.md` is created under
  [`docs/decisions/adr/accepted/`](../../../docs/decisions/adr/accepted/)
- AND the decision references impacted specs and changes

### Requirement: Decision Record Governance

The document lifecycle system MUST govern ADR and DEC primary records with one checked lifecycle for
metadata, semantic decision versions, ledger impact text, canonical machine-readable frontmatter,
supersession, DocOS registry classification, and implementation-link traceability.

#### Scenario: ADR and DEC records share lifecycle checks

- GIVEN a primary ADR or DEC record under `docs/decisions/adr/accepted/`,
  `docs/decisions/adr/archive/`, `docs/decisions/dec/accepted/`, or `docs/decisions/dec/archive/`
- WHEN repository documentation quality gates validate decision records
- THEN the record MUST expose required body metadata, semantic decision versioning, canonical
  frontmatter, supersession edges, registry classification, and implementation-link traceability

### Requirement: Decision Record Family Governance

ADR and DEC decision-record families MUST use one shared family contract for governed layout,
generated artifact placement, and quality-gate coverage, and their primary family roots MUST live
under the `docs/decisions/` decision zone.

#### Scenario: ADR and DEC expose matching family surfaces

- GIVEN ADR and DEC primary record families under `docs/decisions/`
- WHEN `di-effect docs check quality decision-family-symmetry` validates the repository
- THEN each family MUST declare a landing README, accepted directory, archive directory, template
  directory, generated index, dependency map, and implementation link registry
- AND each family MUST use the same canonical decision frontmatter schema
- AND family-local report directories such as `docs/decisions/adr/reports` MUST fail the gate
