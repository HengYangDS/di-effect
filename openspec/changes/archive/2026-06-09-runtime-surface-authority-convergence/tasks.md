# Tasks: runtime-surface-authority-convergence

---

## Status

- State: archived
- Progress: 13/13 completed
- Last Updated: 2026-06-09

---

## Implementation

- [x] Remove inactive task-branch command modules, registry entries, policy files, and tests.
- [x] Remove active runtime-floor and Pydantic optional-family split identity policy identity.
- [x] Remove package-specific portability command surface.
- [x] Collapse Temporal schedule naming and invocation triggers to canonical tokens.
- [x] Remove planning/archive flat-path fallback from semantic link normalization.
- [x] Clean active docs, rules, and live OpenSpec wording to current runtime and ownership terms.
- [x] Regenerate CLI help locks and DocOS metadata artifacts.
- [x] Run focused tests and contract checks.

---

## Validation

- [x] `./di-effect test run --fast tests/unit/di_effect_governance/test_python312_epoch.py ...`
- [x] `./di-effect repo check cli help-contract`
- [x] `./di-effect docs inventory sync --check --no-cache`
- [x] `./di-effect repo openspec official validate control-plane-coordination`
- [x] `./.pixi/envs/di-effect/bin/python -m pytest --no-cov
  tests/unit/di_effect_orchestration/workers/temporal
  tests/unit/di_effect_tooling/test_policy_loader.py
  tests/unit/di_effect_tooling/docs/normalize/test_semantic_links.py -q`
