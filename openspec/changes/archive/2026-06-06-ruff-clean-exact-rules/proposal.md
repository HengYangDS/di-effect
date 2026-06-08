# Enable Clean Exact Ruff Rules

## Summary

Enable zero-debt exact Ruff rules from families that are not yet suitable for full-family blocking
enforcement.

## Why

Some remaining Ruff families still contain large migration surfaces or formatter conflicts, but
individual rules inside those families are already clean and useful. Enforcing those exact rules now
prevents regressions without creating broad ignore budgets or mixing unrelated architectural debt
into this change.

## What Changes

- Add `COM818`, `FLY002`, `INP001`, `PERF101`, `PERF102`, `PERF203`, `PERF401`, `PERF402`,
  `PERF403`, `TC001`, `TC002`, `TC003`, `TC004`, `TC005`, `TC006`, `TC007`, `TC008`, and `TC010` to
  `tool.ruff.lint.extend-select`.
- Keep `COM812` and `COM819` outside the blocking lane because Ruff documents formatter
  compatibility concerns for those trailing-comma rules.
- Expand the quality-entrypoint regression test to require these exact rules.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=ruff-clean-exact-rules; reuse=extend; change=canonical Ruff lint
  policy enables zero-debt exact rules from comma, performance, and type-checking families;
  facet:lifecycle=runtime,validation; facet:surface=python,policy

## Impact

- CI and local Ruff lanes now reject bare tuple trailing-comma mistakes, selected Perflint
  regressions, and selected type-checking import/type-alias regressions.
- Remaining high-debt Ruff families stay visible as separately measured follow-up work.
