# Proposal: absorb-design-prep-module-name-shape-policy

---

## Why

The retained design-prep worktree contains a useful module-layout idea: flat Python module names
that grow long suffix chains should be pushed into semantic subpackages or owner slices. Current
`dev` already has a newer module-layout architecture, so the retained helper cannot be copied
directly, but the capability is still valuable for preventing low-signal module names from becoming
the next layout debt surface.

The same retained rules slice also contains strict lint baseline files. Current rule truth says
tracked lint baselines are retired and missing baseline files mean zero accepted debt, so those
retained baseline files must remain rejected evidence.

---

## What Changes

In scope:

- Add a current-architecture module-layout name-shape rule for targeted governed library scans.
- Add tracked schema policy for suffix-heavy module stems.
- Add focused unit coverage for error, warning, context, and targeted-only behavior.
- Document the name-shape rule in the lint and guideline surfaces.
- Record design-prep exact-path resolutions for the absorbed implementation and rejected baseline
  residue.

Out of scope:

- Copying the retained old `module_layout/results.py` architecture.
- Recreating `rules/lint/baselines/*` files.
- Running a repository-wide naming cleanup.
- Mutating the locked design-prep worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=module-layout-name-shape; reuse=extend; change=targeted module-layout
  proof rejects suffix-heavy governed library module stems through tracked schema policy;
  facet:lifecycle=validation; facet:surface=schema

---

## Impact

- Affected code/config/docs:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/checker.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/rules/surfaces/name_shape.py
    ```

  - `rules/lint/module_layout.schema.json`
  - `rules/lint/README.md`
  - [rules/guidelines/context_rationale.md][ref-1]
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_module_layout_name_shape.py`
  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`

- Operational risk:

  - The new rule is `targeted_only` by default, so it prevents new or touched suffix-heavy library
    modules without converting the existing repository into an unrelated bulk rename task.

[ref-1]: ../../../../rules/guidelines/context_rationale.md
