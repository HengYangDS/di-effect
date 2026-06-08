# Proposal: Examples Notebook Documentation Projection

---

## Why

`examples/index.md` projected executable Python examples, but notebook entries still appeared as
manual rows with no visible executable authority. After adding notebook authority to the catalog,
the index should expose that relationship from the catalog instead of hand-maintained text.

---

## What Changes

In scope:

- Add `render_notebook_catalog_projection()` for `NOTEBOOK_CATALOG`.
- Register an `examples_notebook_catalog` docs auto-block.
- Add a generated notebook projection block to `examples/index.md`.
- Test the renderer and the index projection block.

Out of scope:

- Removing all manual notebook rows from the core and pipeline DSL entrypoint tables.
- Executing notebooks as workflow proof.
- Changing notebook catalog membership.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-notebook-doc-projection; reuse=extend;
  change=examples index documentation must project notebook executable authority from
  `NOTEBOOK_CATALOG` instead of relying only on manual notebook rows; facet:lifecycle=validation;
  facet:surface=docs; facet:authority=derived

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_docs.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/render.py`
  - `tests/integration/examples/test_examples_index.py`
  - `tests/unit/di_effect_tooling/docs/automation/test_auto_blocks_render.py`

- Affected docs:

  - `examples/index.md`

- Interfaces, migrations, or operational risks:

  - No public API change.
  - Documentation projection remains derived from the catalog owner.
