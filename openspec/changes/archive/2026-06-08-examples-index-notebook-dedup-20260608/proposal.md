# Proposal: Examples Index Notebook Deduplication

---

## Why

`examples/index.md` now has a generated notebook catalog projection, but the Core and Pipeline DSL
handwritten tables still repeated notebook paths as `n/a` rows. That duplicated the same lookup
facts
without showing executable authority.

---

## What Changes

In scope:

- Remove handwritten notebook rows from the Core and Pipeline DSL entrypoint tables.
- Keep the generated notebook catalog projection as the only index-level notebook path surface.
- Add a regression test that cataloged notebook paths appear only inside the notebook projection
  block in `examples/index.md`.

Out of scope:

- Removing notebook READMEs.
- Changing notebook catalog membership.
- Changing executable Python example entries.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-index-notebook-dedup; reuse=extend;
  change=examples index notebook paths must be projected from `NOTEBOOK_CATALOG` instead of repeated
  in handwritten entrypoint tables; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=derived

---

## Impact

- Affected docs:

  - `examples/index.md`

- Affected proof:

  - `tests/integration/examples/test_examples_index.py`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - Notebook authority remains catalog-derived.
