# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Docs Knowledge Sedimentation Is Relation-First

Governed documentation MUST route rough knowledge, current authority, derived views, and historical
evidence through declared document relations instead of creating parallel authority surfaces.

#### Scenario: rough knowledge moves by owner relation

- GIVEN a candidate idea, plan, study, or generated finding becomes necessary for current action
- WHEN maintainers promote that knowledge
- THEN the promoted wording MUST move to the narrowest owning surface such as OpenSpec, ADR, DEC,
  guide, operation, package README, or registry
- AND the original rough or historical surface MUST remain evidence, archive, or derivation rather
  than a second current authority

#### Scenario: navigation expands progressively

- GIVEN a reader starts from the docs index or portal
- WHEN the reader needs more detail
- THEN the navigation surface MUST route from role or task entrypoints to the owning authority chain
- AND generated reports, planning archives, studies, and API references MUST be presented as
  derived, historical, exploratory, or reference surfaces according to their actual role

### Requirement: Generated And API Surfaces Stay Non-Canonical Unless They Own The Subject

Generated documentation projections and API reference stubs MUST declare their boundary to avoid
being mistaken for source truth.

#### Scenario: generated docs are tracked projections

- GIVEN a document lives under `docs/_generated/`
- WHEN humans or agents read it
- THEN it MUST be treated as a derived projection over source records, registries, or generated
  analysis inputs
- AND maintainers MUST repair drift by updating the owning source or generator and regenerating the
  projection
- AND maintainers MUST NOT hand-author source authority inside `docs/_generated/`

#### Scenario: API docs are authored Sphinx reference stubs

- GIVEN a document lives under `docs/api/`
- WHEN humans or agents read it
- THEN it MUST be treated as an API reference view over package docstrings and autodoc targets
- AND behavior authority MUST remain with OpenSpec, package code, package README surfaces, and
  accepted decisions as applicable
- AND API stub changes MUST not replace required behavior, decision, or lifecycle changes
