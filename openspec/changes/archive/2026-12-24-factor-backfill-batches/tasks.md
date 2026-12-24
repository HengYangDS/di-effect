# Tasks

## 1. The job

- [x] 1.1 Add `BATCH_BARS`, `_batch_days` and the `batch_bars` argument of `run_bar_factors`, which
      derives each batch in its own transaction and returns every day written and the transactions
      it took. Done when the existing acceptance tests pass unchanged.
- [x] 1.2 Give `derive_bar_factors` the `days` argument, defaulting to every chosen day. Done when
      the two-process race test still passes unchanged.

## 2. Tests and documentation

- [x] 2.1 Acceptance: a backfill larger than the budget commits one snapshot per batch with each
      row carrying its batch's snapshot; a day larger than the budget runs alone; a failing batch
      keeps the batches before it and the next run writes the rest. Done when the three tests pass
      on a real catalog.
- [x] 2.2 Unit: the grouping by bars, and the refused budget. Done when both pass.
- [x] 2.3 Write the `research-factors` delta and describe the batches in the research example's
      README. Done when `openspec validate factor-backfill-batches --strict` passes.
