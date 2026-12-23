# Proposal: Hot-Path Windows Judged Against the Stage Budget

## Why

The hot-path operations guide gives a target budget inside the 5-second SLA at the 99th
percentile: ingest 1.5 s, normalize 0.7 s, aggregate 2.0 s and publish 0.8 s, and a target
degradation order that starts when a stage exceeds its budget for three consecutive windows. The
kit judges none of it, so a caller holding a window's stage latencies has no shared rule that
says which stages are over budget and when degradation is due.

## What Changes

- **A budget judgement.** `judge_hot_path_windows` in `di_effect_data.quality.hot_path_budget`
  takes the stage latencies of ordered windows and returns the stages over budget in the latest
  window, the stages over budget for three consecutive windows, the latest total and the first
  degradation action when one is due.
- **Streaks reset.** A stage within budget (at or below its budget) in a later window resets its
  consecutive count; an invalid window is refused with `ValueError`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the requirement that hot-path windows are judged against the stage
  budget, with its scenarios.

## Impact

- `packages/di-effect-data/src/di_effect_data/quality/hot_path_budget.py`
- `tests/unit/di_effect_data/quality/test_hot_path_budget.py`
- `docs/guides/data-platform/operations/hot-path-sla-5s.md`

Out of scope: measuring latencies, emitting the monitoring signals, the always-on runtime, and
the recovery sequence.
