# Design: Examples Index Notebook Deduplication

## Decision

Keep notebook path facts in the generated notebook catalog projection and remove notebook rows from
handwritten Core and Pipeline DSL entrypoint tables.

## Rationale

The generated block carries the important notebook facts: subject, leaf, notebook path, executable
authority, and boundary. Repeating notebook paths in handwritten tables adds a second maintenance
surface and loses the authority relationship.

## Reuse Decision

Reuse `NOTEBOOK_CATALOG` and the existing index projection test surface. Do not introduce a new docs
generator.

## Boundaries

- Handwritten Python entrypoint tables may continue to summarize executable examples.
- Notebook lookup facts are catalog-derived.
- Notebook READMEs remain local navigation surfaces.
