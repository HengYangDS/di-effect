# Proposal: Align Ty Repo Path Resolution

---

## Why

The upgraded `ty` proof lane exposed a mismatch between runtime import setup and static import
resolution. Repository entrypoints add the repo root and package `src` paths at runtime, while the
`ty` wrapper only projected package and environment paths into `--extra-search-path`.

The proof baseline also needs to remain type-checkable after the stable `ty` upgrade tightens
generic collection inference and dynamic mapping boundaries.

---

## What Changes

In scope:

- Align the repository `ty` command search paths with repo runtime path setup.
- Tighten dynamic payload normalization where package-level `ty` checks need explicit
  `dict[str, object]` or scalar boundaries.
- Preserve existing payload ordering, rendering, and validation behavior.

Out of scope:

- Changing the active Python runtime floor.
- Adding compatibility wrappers, alias shells, or fallback import modules.
- Changing OpenSpec capability ownership or skill activation policy semantics.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=ty-quality-command-static-resolution; reuse=extend; change=Require
  repository `ty` proof lanes to use static search paths and dynamic payload boundaries that match
  the repo runtime path contract under the active stable `ty` release; facet:lifecycle=validation;
  facet:surface=cli; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `di-effect repo check quality ty`
  - `packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/profile_repair/plan.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/snapshot/facet_pressure.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_coverage_matrix.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/skill_activation/model/contracts.py
    ```

  - `tests/unit/di_effect_tooling/python/cli/test_ty.py`

- Interfaces, migrations, or operational risks:

  - Existing command-line interface remains unchanged.
  - The static `ty` search path now includes the repo root before package `src` paths, matching the
    runtime `PYTHONPATH` contract for repo-local examples and tooling surfaces.
