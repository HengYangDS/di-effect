# Change: strict-push-guidelines-link-repair

---

## Why

The 2026-05-19 strict push reached full policy after publication readiness had passed, then failed
on `Check guidelines links` for an archived OpenSpec proposal. That means promotion-readiness still
frontloaded generated artifacts, strict quality audits, and changed tests, but not the full policy
profile that protected branch push actually runs.

## What Changes

- Link the archived guidelines reference that full policy rejected.
- Add the full policy profile as a promotion-readiness command gate.
- Repair the full-profile import-style, format-selection, semantic identifier review, and local
  evidence bootstrap blockers that were hidden behind earlier stop-at-first-failure gates.
- Extend proof-lane execution spec coverage for full-policy publication readiness.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-push-full-policy-preflight; reuse=extend; change=promotion
  readiness must run the full policy profile before strict push so full-policy failures surface
  before remote publication; facet:lifecycle=validation,runtime

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/promotion_readiness_gates.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/sync/format_selection_guide.py
    ```

  - `.config/tooling/repo/format_selection.toml`
  - `.config/tooling/repo/semantic_identifier_review.toml`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_promotion_readiness.py`
  - `openspec/changes/archive/2026-05-18-absorb-extraction
    corpus-module-name-shape-policy/proposal.md`
  - full-profile import-style repair paths

- Interfaces, migrations, or operational risks:

  - Strict promotion-readiness gains one additional read-only gate.
  - Publication readiness takes longer because it now runs the same full policy profile as strict
    push.

## Non-Goals

- Weakening strict push or full policy checks.
- Publishing task or integration branches.
- Removing the archived extraction evidence worktree.
