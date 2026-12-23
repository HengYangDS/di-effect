# Design: Hot-Path Windows Judged Against the Stage Budget

## Context

`docs/guides/data-platform/operations/hot-path-sla-5s.md` states the target budget inside the
5-second hot-path SLA at the 99th percentile (ingest and backhaul 1.5 s, normalize and
deduplicate 0.7 s, aggregate and write 2.0 s, publish 0.8 s) and the target degradation order
that starts when a stage exceeds its budget for three consecutive windows. The kit measures none
of those values and has no rule that reads them.

## Goals / Non-Goals

### Goals

- Judge ordered windows of stage latencies against the four stage budgets.
- Report the stages over budget in the latest window, the streaks that reach three consecutive
  windows, the latest total, and the first degradation action when a streak reaches three.

### Non-Goals

- Measuring latency, emitting signals, or running a hot-path runtime.
- The recovery sequence, the incident record, or the later actions of the degradation order.
- Any stage beyond the four the guide budgets.

## Decisions

- **The four stages are named as the guide's bullets.** `ingest`, `normalize`, `aggregate` and
  `publish`, with budgets 1.5, 0.7, 2.0 and 0.8 seconds, in that order. A window must give every
  stage and no other key; a missing or unknown stage raises `ValueError`.
- **Exceeding is strictly greater than the budget.** A latency equal to the budget is within it.
- **A streak counts consecutive windows backwards from the latest.** A window where a stage is
  at or below its budget resets its count. A stage whose streak reaches three is breached, and
  the judgement names the first action of the target degradation order
  (`drop_heavy_metrics`); otherwise it names none. The threshold defaults to 3 and must be a
  positive integer.
- **Latencies are non-negative finite numbers.** A negative, non-numeric, boolean or non-finite
  value raises `ValueError`, and so does a window sequence that is empty.
- **The total is the sum of the latest window.** It uses `math.fsum` over the four stages and is
  reported beside the per-stage results; no separate total threshold is applied, because the
  four stage budgets already sum to 5.0 s.

## Risks / Trade-offs

- **The judge trusts the latencies it is given.** It does not compute a percentile or know how
  many events a window held; the caller passes the window's stage p99 values.
- **One degradation action is named.** The later actions of the target order belong to the
  operator's recovery, not to the window judgement.
