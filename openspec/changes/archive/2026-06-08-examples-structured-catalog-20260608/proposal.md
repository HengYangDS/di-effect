# Change: Structured Examples Catalog

## Summary

Convert the examples workflow inventory from parallel path tuples into one structured catalog record
set. Keep the existing tuple constants as projections so workflow callers remain stable while the
catalog becomes the single executable owner for subject, leaf, proof kind, workflow lane, e2e
boundary, and support-boundary facts.

## Why

The current examples cleanup removed obsolete topology and added proof-kind tuples, but the catalog
still encodes separate facts in multiple hand-maintained tuples. That shape lets default sweeps,
data-platform sweeps, public entrypoint coverage, and proof-kind classification drift apart.

## What Changes

- subject=examples-catalog reuse=extend facet:lifecycle=implementation
  facet:surface=examples,workflow-catalog facet:authority=repo-ontology-governance

  - Add a structured `ExampleCatalogEntry` owner record set.
  - Derive existing public constants from the record set.
  - Verify record metadata, workflow lanes, default sweep membership, and proof-kind projections in
    examples integration tests.

## Impact

- Affected owner:
  `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_catalog.py`
- Affected proof: `tests/integration/examples/test_examples_index.py`
- No public CLI syntax changes.
