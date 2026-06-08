# Delta for repo-ontology-governance

---

## ADDED Requirements

### Requirement: Examples Documentation Proof Matrix Is Catalog-Derived

The repository examples documentation MUST expose tested proof coverage derived from the structured
examples catalog rather than maintaining separate proof inventories by hand.

#### Scenario: examples README proof matrix matches the catalog

- GIVEN `examples/README.md` describes subject and proof coverage
- WHEN changed-scope proof inspects the README
- THEN the README MUST contain a `DOC-AUTO` proof matrix block rendered from `EXAMPLE_CATALOG`
- AND that block MUST group cataloged public examples by subject and semantic leaf
- AND that block MUST include public entry counts, proof kinds, and workflow lanes
- AND integration tests MUST compare the README block to the renderer output
