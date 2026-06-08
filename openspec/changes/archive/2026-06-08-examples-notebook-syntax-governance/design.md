# Design: Examples Notebook Syntax Governance

## Decision

Add static notebook code-cell validation to the existing examples catalog integration test.

## Rationale

The repository intentionally keeps notebooks outside workflow execution. A static gate gives earlier
feedback for syntax drift without introducing a second proof runner or kernel dependency. It also
keeps the authority model simple: Python examples own execution proof, notebooks remain plain
interactive projections.

## Reuse Decision

Reuse `NOTEBOOK_CATALOG`, `PUBLIC_NOTEBOOK_PATHS`, and the repository JSON loader already used by
the examples tests. Do not add a notebook parser abstraction or notebook execution harness.

## Boundaries

- The test may parse code cell source with Python `ast`.
- The test may reject line prefixes that only work in notebook frontends.
- The test must not execute notebook code or mutate notebook files.
