# Change: Examples Notebook Boundary

## Summary

Bring interactive examples notebooks under catalog governance without turning them into workflow
proof gates. Clean notebook wording that still described production posture, solution blocks, or old
fluent API examples.

## Why

Python public examples are now cataloged and tested, but notebooks still sit outside the executable
examples boundary. They should remain interactive references while tests prove that tracked
notebooks are clean, output-free, correctly placed, and written in current subject/proof language.

## What Changes

- subject=examples-notebooks reuse=extend facet:lifecycle=implementation
  facet:surface=examples,notebooks facet:authority=repo-ontology-governance

  - Add notebook catalog records for core and pipeline DSL notebooks.
  - Add integration tests for notebook placement, metadata, cleared outputs, and obsolete wording.
  - Update notebook text to current runtime-boundary and reference-answer language.

## Impact

- Affected owner: `example_catalog.py`
- Affected references: `examples/**/notebooks/**/*.ipynb`
- Affected proof: `tests/integration/examples/test_examples_index.py`
- No notebook is added to default workflow proof.
