# Proposal: Fix YouTrack Admin Recovery Docstrings

______________________________________________________________________

## Why

Full policy is now down to documentation and process drift in the local YouTrack
admin-recovery helpers. The runtime recovery path, Hub token flow, and MCP smoke
now work end to end, but pydoclint still requires the helper docstrings in the
recovery verification and Hub API modules to match the live signature contract.

This change records that narrow cleanup as tracked work so policy closure does
not fail on undocumented maintenance-only edits.

______________________________________________________________________

## What Changes

In scope:

- Align helper docstrings in the local YouTrack admin-recovery verification and
  Hub API modules with the active pydoclint contract.
- Keep signatures, request behavior, and recovery logic unchanged.
- Re-run the repository-generated metadata surfaces that drift after adding the
  tracked change artifacts.

Out of scope:

- Changing local YouTrack admin-recovery behavior.
- Changing Hub request payloads, environment resolution, or MCP wiring.
- Broadening the cleanup into unrelated docstring or typing work.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=youtrack-admin-recovery-docstrings; reuse=reuse;
  change=keep local YouTrack admin-recovery helper documentation aligned with
  the policy-enforced pydoclint contract so runtime recovery changes do not
  block policy closure on documentation drift alone

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/youtrack_admin_recovery_verification.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/youtrack_hub_api.py`
  - `docs/_meta/catalog.json`

- Interfaces, migrations, or operational risks:

  - No runtime interface or behavior changes.
  - Validation remains pydoclint plus the standard `run_policy --mode full`
    lane.
