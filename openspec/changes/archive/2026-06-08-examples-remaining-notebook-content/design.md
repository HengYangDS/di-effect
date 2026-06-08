# Design: Examples Remaining Notebook Content

## Decision

Treat each notebook as an authored interactive projection of one executable example. The notebook
may explain the flow, but code cells must use the same canonical imports and runner patterns as the
referenced Python example.

## Rationale

The examples catalog already separates proof-owned Python entrypoints from interactive notebooks.
That split should stay intact. The defect is content drift: notebook snippets had become a second,
less accurate tutorial surface. Static catalog governance is sufficient here because the notebooks
remain output-free references and the executable examples continue to own workflow proof.

## Reuse Decision

Reuse `NOTEBOOK_CATALOG` and the existing examples index tests. Extend them with targeted required
terms for each notebook instead of adding a new notebook registry, notebook runner, or generated
content pipeline.

## Boundaries

- Notebooks must reference their executable authority examples.
- Notebook code cells must use canonical public imports for the subject they teach.
- Notebook files must remain output-free and execution-count-free.
- Notebook execution remains a local sanity check, not a workflow proof contract.
