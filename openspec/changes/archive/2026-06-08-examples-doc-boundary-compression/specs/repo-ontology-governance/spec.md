## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories, and the
topology contract MUST be enforced by executable changed-scope proof.

#### Scenario: examples docs keep catalog facts in owner projections

- GIVEN a maintainer edits `examples/README.md`, `examples/index.md`, or
  `examples/catalog-governance.md`
- WHEN examples documentation is validated
- THEN exact public example path inventories MUST appear only through generated catalog projections
  or executable catalog owner code
- AND `examples/README.md` MUST remain a top-level boundary and proof-summary surface rather than a
  public entrypoint inventory
- AND `examples/index.md` MUST remain the generated lookup surface rather than a parallel
  handwritten catalog
- AND `examples/catalog-governance.md` MUST describe durable maintenance rules rather than one-pass
  progress phases
