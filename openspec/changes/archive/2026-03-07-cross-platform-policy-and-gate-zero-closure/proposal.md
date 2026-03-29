---
id: CHG-20260307-cross-platform-policy-and-gate-zero-closure
status: accepted
owner: unassigned
date: 2026-03-07
summary: Externalized `check_cross_platform_compat` defaults into `di_effect_tooling.repo.cross_platform_compat_policy`.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-07 Cross-Platform Policy and Gate-Zero Closure

---

## Summary

- Externalized `check_cross_platform_compat` defaults into
  `di_effect_tooling.repo.cross_platform_compat_policy`.

- Added report-path policy key to `.config/ci/cross-platform-compat.toml`.
- Cleared markdownlint MD013 debt in governance/docs/changelog surfaces.
- Closed full-policy blockers by synchronizing generated governance and CLI artifacts.

**From Scope:**

- Added:

  - [packages/di-effect-tooling/src/di_effect_tooling/repo/cross_platform_compat_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/cross_platform_compat_policy.py)
  - [tests/unit/di_effect_tooling/test_cross_platform_compat_policy.py](../../../../tests/unit/di_effect_tooling/test_cross_platform_compat_policy.py)
  - [openspec/changes/archive/2026-03-07-cross-platform-policy-and-gate-zero-closure/](.)

- Updated:

  - [scripts/checks/check_cross_platform_compat.py](../../../../scripts/checks/check_cross_platform_compat.py)
  - [.config/ci/cross-platform-compat.toml](../../../../.config/ci/cross-platform-compat.toml)
  - [tests/unit/scripts/test_check_cross_platform_compat.py](../../../../tests/unit/scripts/test_check_cross_platform_compat.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_policy.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py)
  - [scripts/maintenance/run_temporal_worker.py](../../../../scripts/maintenance/run_temporal_worker.py)
  - Markdown docs/changelog files with MD013 line wrapping.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- Cross-platform governance now has a dedicated policy module boundary:
  script logic consumes one policy source instead of local fallback constants.

- Policy report output path is declared in TOML (`[report].default_path`) and
  consumed via policy constants.

- Changed-file module layout and Python 3.6 compatibility are enforced with the
  same structural rules used by the full policy lane.

- Policy modules now bind loader application through `_POLICY_APPLY_RESULT`
  assignments so import-time initialization remains explicit and layout-safe.

---

## Risks

- None.

---

## Validation

- `python scripts/checks/check_markdown_lint.py --no-cache`
- `python scripts/checks/check_cross_platform_compat.py`
- `python scripts/checks/check_module_layout.py`
- `python -m pytest --no-cov -q`:

```bash
python -m pytest --no-cov -q \
  tests/unit/di_effect_tooling/test_cross_platform_compat_policy.py \
  tests/unit/scripts/test_check_cross_platform_compat.py \
  tests/unit/di_effect_tooling/test_section_governance_policy.py \
  tests/unit/scripts/test_run_temporal_worker.py
```

- `python -m scripts.run.run_policy --mode full`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
