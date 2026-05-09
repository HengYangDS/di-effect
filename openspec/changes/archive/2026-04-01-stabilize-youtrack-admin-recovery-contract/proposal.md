# Proposal: Stabilize YouTrack admin recovery contract

## Why

The package-owned YouTrack admin recovery implementation is reused by outer command surfaces and
runtime manager flows. The contract needs to stay importable and policy-compliant without depending
on wrapper-only CLI helpers inside the package module.

---

## What Changes

- Keep `di_effect_tooling.work_tracking.admin_recovery.api` as the package-owned recovery
  implementation.
- Keep script surfaces as thin wrappers that adapt CLI/runtime concerns around the package module.
- Align docs and package metadata so the recovery flow stays policy-clean and operator-facing paths
  remain explicit.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=package-owned YouTrack admin recovery logic MUST remain reusable from
  outer command and runtime-manager surfaces without importing wrapper-only CLI runtime helpers
  directly; facet:surface=package,script; facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/admin_recovery` `control.py`
  ([source][ref-1])
- [`packages/di-effect-tooling/pyproject.toml`][ref-2]
- [`tools/youtrack/README.md`](../../../../tools/README.md)

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking/providers.py
[ref-2]: ../../../../packages/di-effect-tooling/pyproject.toml
