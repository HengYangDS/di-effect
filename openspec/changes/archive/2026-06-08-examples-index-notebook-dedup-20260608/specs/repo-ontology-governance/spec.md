## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories, and the
topology contract MUST be enforced by executable changed-scope proof.

#### Scenario: examples navigation resolves public entrypoints through semantic leaves

- GIVEN a maintainer opens the tracked examples navigation surfaces
- WHEN `examples/index.md` lists lookup entries for public examples
- THEN the index MUST group entries by the semantic top-level examples subjects
- AND data-platform entries MUST resolve through the canonical `examples/data_platform/` leaves
- AND the index MUST contain a tested catalog projection block derived from the structured examples
  catalog
- AND the index MUST contain a tested notebook projection block derived from `NOTEBOOK_CATALOG`
- AND the notebook projection block MUST show each notebook's executable reference authority
- AND cataloged notebook paths MUST NOT be repeated in handwritten index tables outside the notebook
  projection block
- AND the index MUST NOT promote private `_...` helper paths as standalone example families
- AND the index MUST NOT represent generated runtime output under `examples/` as authored example
  truth
