# Design: Pre-Push Strict Audit Scoped Cache

## Evidence

`var/reports/hooks/pre-push.events.jsonl` records a live same-stage residual:
`policy_full=227.69s > budget=150.00s`. The paired policy timing row shows `quality.strict_audits`
at `71.67s`, followed by CLI smoke and quality-tooling inventory. The current scanner correctly
keeps the residual open because the following clean pre-push row has `policy_full=0.0`.

## Owner Surfaces

- Strict audit execution owner:
  `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/cli/audits.py`
- Strict audit cache owner:
  `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/cache.py`
- Policy preflight owner:
  `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight/quality/checks.py`
- Requirement owner: `openspec/specs/proof-lane-execution/spec.md`

## Rule

For each strict-audit mode, a previous clean cache entry proves unchanged files only when all of
these hold:

- the cached mode entry contains `head`, `dirty`, and `runtime` repo-state fields;
- the current mode repo-state has the same runtime/config state;
- dirty-state is either identical or the worktree is clean;
- git can enumerate changed files between cached and current HEAD for that mode's governed scope;
- the resulting changed file list is non-empty and file-scoped execution is supported for the mode.

When those facts hold, the mode reruns only changed files. When they do not hold, the mode keeps the
existing full-scope execution path.

## Tradeoff

This keeps the proof lane strong because the previous clean cache still covers unchanged files and
the current invocation proves changed files. It is narrower than adding a new projection or
rewriting pre-push policy planning, and it targets the dominant residual without changing the
publication contract.
