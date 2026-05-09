# Tasks: datafy-mapping-helper-usage-policy

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm this slice stays on `check_mapping_helper_usage` and avoids the separate
  `support.py` workstream.
- [x] 0.2 Route the change to `proof-lane-execution`.

---

## Implementation

- [x] 1.1 Add the tracked `mapping_helper_usage.toml` policy and register it in config-layout
  governance.
- [x] 1.2 Add `di_effect_tooling.repo.mapping_helper_usage_policy` with strict loading and
  normalized exports.
- [x] 1.3 Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to source rule inventory from the loader while keeping the same proof entrypoint.

- [x] 1.4 Update targeted tests for the new policy surface and checker behavior.

---

## Validation

- [x] 2.1 Run focused pytest for mapping-helper policy, checker, and config-layout surfaces.
- [x] 2.2 Run `openspec validate --changes` and `git diff --check`.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.
