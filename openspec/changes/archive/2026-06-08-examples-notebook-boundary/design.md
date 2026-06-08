# Design: Examples Notebook Boundary

## Decision

Add `NOTEBOOK_CATALOG` beside the Python examples catalog, but keep notebooks out of
`PUBLIC_EXAMPLE_PATHS` and workflow sweeps. Tests inspect notebook JSON metadata and source text
instead of executing notebooks.

## Rationale

Notebooks are useful interactive references, but they are not stable proof gates. Cataloging them
lets the repository enforce placement, no tracked outputs, and current wording without introducing
optional dependency execution or long-running notebook proof.

## Reuse Decision

Extend `example_catalog.py` and the existing examples integration test surface. Do not introduce a
new notebook runner, generated notebook directory, or public command wrapper.

## Boundaries

- Notebook JSON remains authored source under `examples/<subject>/notebooks/`.
- Notebook outputs and execution counts remain absent from tracked files.
- Python examples and data-platform workflows remain the executable proof lanes.
