# Proposal: Semantic Runtime Naming

---

## Why

Active code and proof surfaces still use `support` as a catch-all label for runtime bindings,
fixtures, primitives, and lifecycle helpers. That makes caller intent harder to inspect and leaves
retired import paths such as `di_effect_tooling.cli.runtime_support` in executable code.

The same residue appears in module-layout proof naming: underscore test helper files are routed as
`test_support`, even when the contract is specifically test fixtures, doubles, assertion helpers, or
proof primitives.

---

## What Changes

In scope:

- Rename active `di_effect_tooling.cli.runtime_support` imports and package paths to
  `di_effect_tooling.cli.runtime`.
- Rename active test and tooling `support` modules to concrete fixture, double, primitive,
  lifecycle, linked-checkout, or binding names.
- Update module-layout proof context wording from `test_support` to `test_fixture`.
- Remove retired `support` package paths rather than preserving compatibility wrappers.

Out of scope:

- Rewriting archived historical records solely for terminology.
- Renaming `runtime_supported` state fields where the word means a boolean capability state.
- Reintroducing forwarding modules for removed import paths.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=semantic-runtime-naming; reuse=reuse; facet:lifecycle=active;
  facet:surface=runtime; facet:authority=package-source; change=CLI runtime imports use the concrete
  `cli.runtime` package instead of the retired `cli.runtime_support` name.
- `proof-baseline`: subject=semantic-runtime-naming; reuse=reuse; facet:lifecycle=active;
  facet:surface=proof; facet:authority=policy-config; change=module-layout proof routing uses
  concrete fixture context naming instead of broad test-support terminology.

---

## Impact

- Affected code/tests:

  - CLI runtime imports under `packages/`, `.githooks/`, and tests.
  - Test fixture modules, task-branch lifecycle helpers, task-worktree linked checkout helpers, and
    workflow execution primitives.
  - Module-layout schema and proof tests.

- Interfaces, migrations, or operational risks:

  - Removed names do not receive alias shells or compatibility modules.
  - Callers must import the concrete package/module paths directly.
