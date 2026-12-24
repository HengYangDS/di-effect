# Proposal: Derive a Long Backfill in Batches of Days

## Why

A full recompute of the daily bar factors derives every listed day in one transaction: one SQL
statement with a branch per day and one Arrow table for all of them. Measured on 2026-12-24 on
generated minute bars with a local catalog: 60 million bars in one run took 8.3 GB of memory
(250 days x 1,000 instruments) and 72 million bars took 6.8 GB (60 days x 5,000 instruments), about
0.14 GB per million bars; a full year at 5,000 instruments (300 million bars) extrapolates to about
41 GB. A new factor version recomputes every listed day, so a full recompute meets that limit.

## What Changes

- `run_bar_factors` groups the days it writes into batches whose manifest bar counts fit a budget
  (`BATCH_BARS`, 20 million bars, or the `batch_bars` argument) and derives each batch in its own
  transaction. A day whose bars exceed the budget runs alone.
- `derive_bar_factors` takes the days of one batch (`days`); without them it keeps deriving every
  chosen day in the caller's transaction.
- A failed batch leaves the batches before it committed; the next run writes only the days that
  remain.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-factors`: adds the requirement `A long backfill is derived in batches of bounded size`,
  and `A day is recomputed only when its source digest or the factor version changed` names the
  batch's transaction.

## Impact

- `examples/data_platform/research/pipeline.py`, its README, its unit and acceptance tests, and the
  `research-factors` spec delta.

Out of scope: the time of the stamp check; the shape of the factor table; the number of factors.
