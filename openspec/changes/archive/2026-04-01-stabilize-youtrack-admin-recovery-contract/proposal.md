# Proposal: Stabilize YouTrack admin recovery contract

## Why

The package-owned YouTrack admin recovery implementation is reused by script entrypoints and runtime
manager flows. The contract needs to stay importable and policy-compliant without depending on
script-only CLI helpers inside the package module.

______________________________________________________________________

## What Changes

- Keep `di_effect_tooling.work_tracking.youtrack_admin_recovery` as the package-owned recovery
  implementation.
- Keep script surfaces as thin wrappers that adapt CLI/runtime concerns around the package module.
- Align docs and package metadata so the recovery flow stays policy-clean and operator-facing paths
  remain explicit.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=package-owned YouTrack admin recovery logic MUST remain reusable from
  script and runtime-manager entrypoints without importing script-only CLI runtime helpers directly;
  facet:surface=package,script; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- [`packages/di-effect-tooling/src/di_effect_tooling/work_tracking/youtrack_admin_recovery.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/youtrack_admin_recovery.py)
- [`packages/di-effect-tooling/pyproject.toml`](../../../../packages/di-effect-tooling/pyproject.toml)
- [`tools/youtrack/README.md`](../../../../tools/youtrack/README.md)
