## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
and MUST reject top-level roots that are only audience, lifecycle, packaging, helper, or
artifact-state axes.

#### Scenario: examples navigation resolves public entrypoints through semantic leaves

- GIVEN a maintainer opens the tracked examples navigation surfaces
- WHEN `examples/index.md` lists lookup entries for public examples
- THEN the index MUST group entries by the semantic top-level examples subjects
- AND data-platform entries MUST resolve through the canonical `examples/data_platform/` leaves
- AND the index MUST NOT promote private `_...` helper paths as standalone example families
- AND the index MUST NOT represent generated runtime output under `examples/` as authored example
  truth
