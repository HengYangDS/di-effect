# Design: Examples Documentation Projection

## Decision

Render the index catalog projection from a package helper that consumes `EXAMPLE_CATALOG`. The
helper
does not select examples or define workflow behavior; it only renders a stable Markdown projection
for docs tests.

## Rationale

Keeping the projection helper separate from `example_catalog.py` preserves the catalog boundary:
catalog owns facts, docs projection owns Markdown formatting. A precise test over the `DOC-AUTO`
block is sufficient to prevent drift without adding a new public command surface or top-level
metadata directory.

## Reuse Decision

Extend the existing examples catalog and examples integration tests. Do not introduce a new docs
authority, generated directory, wrapper command, or separate manifest.

## Boundaries

- This phase governs the `examples/index.md` catalog projection.
- Existing narrative lookup tables remain for readability.
- Phase 3 may further compress narrative tables after code-shape and leaf semantics settle.
