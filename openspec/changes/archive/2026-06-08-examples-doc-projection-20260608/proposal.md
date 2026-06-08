# Change: Examples Documentation Projection

## Summary

Add a tested documentation projection for the public examples catalog so the examples index reflects
the structured catalog without becoming a second hand-maintained inventory.

## Why

The examples catalog is now structured, but `examples/index.md` still contains narrative tables that
could drift from catalog metadata. A small projection helper and exact index-block test keep the
human lookup surface tied to the catalog owner.

## What Changes

- subject=examples-doc-projection reuse=extend facet:lifecycle=implementation
  facet:surface=examples,docs facet:authority=repo-ontology-governance

  - Add a Markdown projection helper for public catalog records.
  - Add a `DOC-AUTO` catalog projection block to `examples/index.md`.
  - Add integration coverage proving that projection block matches `EXAMPLE_CATALOG`.

## Impact

- Affected docs: `examples/index.md`, `examples/catalog-governance.md`
- Affected code: `di_effect_tooling.workflow.execution.example_docs`
- Affected proof: `tests/integration/examples/test_examples_index.py`
- No public CLI syntax changes.
