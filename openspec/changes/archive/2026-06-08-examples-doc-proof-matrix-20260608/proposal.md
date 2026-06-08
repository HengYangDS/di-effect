# Proposal: Examples Documentation Proof Matrix

---

## Why

`examples/index.md` already projects the public catalog, but `examples/README.md` still summarized
subject and proof coverage mostly by hand. That leaves a drift path between the executable
`EXAMPLE_CATALOG` and the examples landing documentation.

This change adds a catalog-derived proof matrix to the README and tests the projection.

---

## What Changes

In scope:

- Add a renderer for an examples subject/leaf proof matrix.
- Add a `DOC-AUTO` proof matrix block to `examples/README.md`.
- Add integration coverage that compares the README block with the renderer output.
- Add repo ontology governance wording that examples proof matrices must be catalog-derived.

Out of scope:

- Removing all narrative tables from `examples/README.md`.
- Changing example workflow selection, proof kinds, or payload behavior.
- Changing data-platform support claims.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-doc-proof-matrix; reuse=extend;
  change=examples landing documentation must expose a tested proof matrix derived from the
  structured examples catalog; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_docs.py`
  - `examples/README.md`
  - `tests/integration/examples/test_examples_index.py`
  - `openspec/specs/repo-ontology-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - README proof coverage now fails tests when it drifts from `EXAMPLE_CATALOG`.
