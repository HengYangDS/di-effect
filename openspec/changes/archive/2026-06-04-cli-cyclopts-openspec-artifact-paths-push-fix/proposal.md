# Proposal: CLI Cyclopts OpenSpec Artifact Paths Push Fix

---

## Why

The OpenSpec artifact-paths Cyclopts migration updated the interface snapshot but missed the lower
policy-loader snapshot in `test_cli_framework_policy.py`. Local pre-push changed-tests caught the
gap before remote publication. The fix should move that proof into the task branch instead of
letting hosted CI become the first detector.

## What Changes

- Add `repo.openspec.check.artifact-paths` to the policy-loader default snapshot.
- Record runtime-readiness proof that Cyclopts pilot policy edits must update both interface and
  policy-loader snapshots.

## Non-Goals

- No runtime code change.
- No registry or pilot policy change beyond the already integrated migration commit.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cyclopts-pilot-policy-loader-snapshot; reuse=extend; change=pilot
  policy edits MUST update the policy-loader default snapshot as part of local changed-test closure.
