# Proposal: examples-catalog-proof-inventory

---

## Why

The examples tree had converged physically into semantic roots, but the executable truth was still
split across hand-maintained workflow constants, navigation docs, and tests. That allowed examples
to claim current support while default proof still ran stale code paths.

This change makes the workflow inventory explicit and package-owned, then treats `examples/index.md`
as the human projection over that inventory.

---

## What Changes

In scope:

- Add one workflow-owned examples catalog for public Python entrypoints, default sweep entries,
  runnable data-platform entries, spec-source entries, and opt-in e2e entries.
- Route examples workflow controls through the catalog.
- Require the examples index test to cover every cataloged public Python entrypoint.
- Repair public examples that still used stale current APIs.
- Document the remaining follow-up plan and opt-in e2e proof boundary.

Out of scope:

- Moving examples into a new topology.
- Adding compatibility wrappers for retired import paths.
- Treating provider execution, provider persistence, target schedulers, target engines, metadata
  portals, or model registries as current support.
- Making notebooks part of the default proof closure.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-catalog-proof-inventory; reuse=extend;
  change=examples workflow inventory becomes the executable owner for public entrypoint proof
  selection while examples navigation remains its human projection; facet:lifecycle=implementation,
  validation; facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `examples/`
  - `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/`
  - `tests/integration/examples/`
  - `tests/unit/di_effect_tooling/workflow/execution/`

- Interfaces, migrations, or operational risks:

  - `di-effect repo workflow examples` now includes the provider DI example in its default sweep.
  - `di-effect repo workflow data-platform examples` now covers all runnable public data-platform
    examples while keeping the quant daily e2e example behind `--include-e2e`.
