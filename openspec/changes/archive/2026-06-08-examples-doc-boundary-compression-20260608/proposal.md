# Proposal: Examples Doc Boundary Compression

---

## Why

The examples docs had converged structurally, but `README.md`, `index.md`, and
`catalog-governance.md` still carried hand-written inventories and one-pass planning language beside
the generated catalog projections. That gives maintainers multiple places to update the same public
path, proof-kind, or workflow-lane fact.

---

## What Changes

In scope:

- Compress `examples/README.md` to top-level boundary, run commands, proof matrix, and navigation
  responsibility.
- Compress `examples/index.md` so exact public entrypoint lookup lives in generated catalog
  projections rather than duplicate hand-written tables.
- Rewrite `examples/catalog-governance.md` as a durable maintenance contract for catalog ownership,
  notebooks, projections, and proof closure.
- Add regression tests that reject public example paths outside the generated index projections and
  README catalog boundaries.

Out of scope:

- Changing the examples catalog inventory.
- Changing rendered catalog table structure.
- Changing workflow command behavior.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-doc-boundary; reuse=extend; change=examples docs
  must keep catalog facts in executable catalog owner or generated projections instead of
  hand-written parallel inventories; facet:lifecycle=implementation; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected docs:

  - `examples/README.md`
  - `examples/index.md`
  - `examples/catalog-governance.md`

- Affected proof:

  - `tests/integration/examples/test_examples_index.py`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - No catalog entry is added, removed, or reclassified.
