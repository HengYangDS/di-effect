# Tasks: Ty Full Policy Profile Gate

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-05

## Implementation

- [x] Add `ty_changed_only` to policy profile defaults and named cached profiles.
- [x] Add `DI_EFFECT_POLICY_TY_CHANGED_ONLY` and CLI `--ty-changed-only/--ty-full` controls.
- [x] Thread `ty_changed_only` through changed-scope resolution and policy evidence metadata.
- [x] Thread `ty_changed_only` through the policy step-builder request.
- [x] Make `Check ty` use full-scope commands when profiles resolve `ty_changed_only=false`.
- [x] Synchronize runbook, just recipe, and generated quality inventory projections.
- [x] Add focused tests for full and changed-scope `ty` profile behavior.
- [x] Validate focused tests, docs/OpenSpec gates, skill gates, and changed-scope policy.
- [x] Archive the OpenSpec change and rerun post-archive gates.
