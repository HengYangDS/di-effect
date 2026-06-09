# Change: strict-push-full-profile-repair

---

## Why

Publication readiness passed, but strict push still failed during the full profile because strict
quality audits were not part of the promotion-readiness gate graph. That created another
back-and-forth loop: Ruff UP032 diagnostics and archived OpenSpec Markdown formatting were only
visible after the remote push attempt began.

## What Changes

- Add the strict quality audit command to promotion-readiness gates so publication readiness can
  fail before strict push.
- Repair the current full-profile Ruff UP032 diagnostics.
- Format archived OpenSpec Markdown files that strict markdownlint now scans in full mode.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-full-profile-preflight; reuse=extend; change=promotion
  readiness must include the strict quality audit gate so full-profile strict push failures surface
  before remote publication; facet:lifecycle=validation,runtime

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/promotion_readiness_gates.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_promotion_readiness.py`
  - strict-profile Ruff and archived OpenSpec Markdown repair paths

- Interfaces, migrations, or operational risks:

  - Promotion-readiness gate output gains one additional read-only gate row.
  - Publication readiness may take longer when strict quality audit cache is cold, but failures are
    visible before strict push.

## Non-Goals

- Changing strict-push semantics.
- Weakening full-profile checks.
- Removing the archived extraction evidence worktree.
