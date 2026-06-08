# Proposal: Examples Auto-Block Sync

---

## Why

The examples catalog projection blocks were generated from `EXAMPLE_CATALOG`, but they were not
registered with `di-effect docs auto-blocks`. Markdown formatting drift could therefore change the
checked examples tables while the auto-block freshness command still reported success.

## What Changes

In scope:

- Register the examples public catalog and proof matrix blocks with the docs auto-block governance
  policy.
- Render the examples projections through the existing catalog-backed `example_docs` helpers.
- Preserve the existing `:start` marker shape used by the examples documents.
- Align the examples projection renderer with the repository Markdown table format.

Out of scope:

- Changing the examples catalog facts.
- Adding alias modules or duplicate projection owners.
- Changing non-example auto-block marker text.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=examples-catalog-auto-blocks; reuse=extend; change=Examples catalog
  projection blocks must be governed by the docs auto-block runtime and derived from the canonical
  examples catalog renderer; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local

## Impact

- `.config/tooling/docs/governance.toml`
- `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/`
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/example_docs.py`
- `examples/index.md`
- `examples/README.md`
- `tests/integration/examples/test_examples_index.py`
