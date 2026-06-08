# Design: Examples Notebook Documentation Projection

## Decision

Render notebook authority documentation from `NOTEBOOK_CATALOG` through the existing examples docs
projection helpers and auto-block renderer.

## Rationale

The catalog owns notebook paths and executable authority references. The index should show those
facts without becoming a second owner. A generated `DOC-AUTO` block keeps `examples/index.md`
readable while tests compare it directly with the renderer output.

## Reuse Decision

Extend `example_docs.py`, the existing docs auto-block registry, and existing examples index tests.
Do not introduce a second notebook docs generator.

## Boundaries

- `NOTEBOOK_CATALOG` owns notebook authority facts.
- `examples/index.md` displays a generated projection only.
- Notebook files remain interactive references outside workflow proof sweeps.
