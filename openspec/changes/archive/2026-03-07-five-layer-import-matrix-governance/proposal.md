---
id: CHG-20260307-five-layer-import-matrix-governance
status: accepted
owner: unassigned
date: 2026-03-07
summary: Extended internal import governance policy with explicit five-layer matrix controls:.
links:
  spec:
  decision:
ssot_refs: []
---

# Internal Imports: Five-Layer Matrix Governance Rollout

---

## Summary

- Extended internal import governance policy with explicit five-layer matrix controls:
- package-to-layer mapping for all internal packages;
- path-to-layer mapping for `tests/examples/scripts/tools`;
- source-layer -> target-layer allowed import matrix.
- tightened layer matrix to remove same-layer coupling for `tier2`, `tier4`, and `tier5`.
- added `scripts/examples/tools` path-level target package allowlists for stricter boundaries.
- expanded path-level target package allowlists to include `tests/` for explicit test-surface
  governance.

- upgraded path-level package allowlists from optional to mandatory for any configured path-layer
  source root.

- Upgraded `check_internal_imports` from Layer-4 internal-only checks to full matrix enforcement
  across configured scan roots.

- Kept existing Layer-4 core internal-prefix and primitive-shadow guardrails as mandatory checks.
- Added policy and checker tests to lock behavior and override loading semantics.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `.config/tooling/repo/internal_imports.toml`
- [packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py)
- [scripts/checks/check_internal_imports.py](../../../../scripts/checks/check_internal_imports.py)
- [tests/unit/di_effect_tooling/test_internal_imports_policy.py](../../../../tests/unit/di_effect_tooling/test_internal_imports_policy.py)
- [tests/unit/scripts/test_check_internal_imports.py](../../../../tests/unit/scripts/test_check_internal_imports.py)
- [scripts/README.md](../../../../scripts/README.md)

---

## Spec Delta

- SSOT-16 now enforces a first-class layer matrix, not only Layer-4 core-internal import bans.
- Architecture governance scope explicitly covers `packages/tests/examples/scripts/tools` with
  path-layer policy.

- Policy schema for internal imports includes new `[layers]` section:
- `enabled`
- `[[package_layers]]`
- `[[path_layers]]`
- `[[allowed_layer_imports]]`
- `[[path_allowed_packages]]`

---

## Risks

- None.

---

## Validation

- `python -m ruff check scripts/checks/check_internal_imports.py`
- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py`
- `python -m ruff check tests/unit/scripts/test_check_internal_imports.py`
- `python -m ruff check tests/unit/di_effect_tooling/test_internal_imports_policy.py`
- `python -m pytest tests/unit/di_effect_tooling/test_internal_imports_policy.py -q -o addopts=`
- `python -m pytest tests/unit/scripts/test_check_internal_imports.py -q -o addopts=`
- `python -m scripts.checks.check_internal_imports`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
