# Design: absorb-design-prep-module-name-shape-policy

---

## Context

The retained implementation lives in an older module-layout topology:

- `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/name_shape.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/results.py`
- `tests/unit/di_effect_tooling/test_module_layout_name_shape.py`

Current `dev` has moved module-layout checks into the `checker.py` plus `rules/*` architecture.
Therefore the correct absorption is semantic, not a file-level transplant.

The retained rules slice also proposes `rules/lint/baselines/*` files. Current rule truth explicitly
rejects accepted-debt baseline files under `rules/lint/`, so those retained files are closed as
rejected residue.

---

## Decisions

- Implement the rule under `di_effect_tooling.repo.module_layout.rules.surfaces.name_shape` so it
  matches current checker ownership.
- Wire the rule into `check_file` after context promotion so CLI modules promoted out of `library`
  do not accidentally inherit library-only naming limits.
- Keep the default policy scoped to `library` context, `targeted_only = true`, 42 characters, and 5
  underscore tokens.
- Treat authority-id style stems such as `adr_001_*` as non-offenders.
- Keep retained strict lint baseline files rejected; do not recreate a debt-baseline directory.

---

## Validation Plan

- Run focused name-shape tests.
- Run changed-scope module-layout proof with no cache.
- Run OpenSpec change/spec validation and artifact checks.
- Run fast docs checks for touched rules/OpenSpec docs.
- Run design-prep resolution, terminal, and triage accounting.

---

## Open Questions

- None.
