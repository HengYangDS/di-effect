# Design: Derive a Long Backfill in Batches of Days

## Context

`run_bar_factors` wraps `derive_bar_factors` in one `run_ducklake_transaction`. The work reads the
export manifest and the digests the factor table holds, chooses the listed days whose digest or
factor version differs, checks each chosen day's stamp, derives all of them in one SQL (`UNION ALL`
over the days) into one Arrow table, and replaces them in one commit.

The memory of that transaction grows with the bars of every chosen day: the measurement of
2026-12-24 (`build/evidence/factor-scale/REPORT.md`) read 8.3 GB for 60 million bars and 6.8 GB for
72 million bars, while the stamp check took 60 to 90 % of the time and only 0.4 to 1.1 GB. A daily
run of one new day is small (1.3 s and 0.7 GB at 5,000 instruments); a full recompute, which a new
factor version triggers, is the case at risk.

## Goals / Non-Goals

**Goals:** bound the memory of one transaction by a batch of days, whatever the length of the
backfill.

**Non-Goals:** speeding up the stamp check; changing the factor table's shape; limiting the number
of factors.

## Decisions

### 1. One batch is one transaction

The chosen days, in day order, fill a batch until adding the next day would put the batch's bars
over the budget; a day whose bars alone exceed the budget runs in a batch of its own. The bars of
a day are the `rows` of its latest manifest revision, which the manifest already holds. Each batch
is one `run_ducklake_transaction` around `derive_bar_factors(days=batch)`.

### 2. The budget is a count of bars

`BATCH_BARS` is 20 million bars: at the measured 0.14 GB per million bars a batch stays near 3 GB.
It is an argument of `run_bar_factors` so that a caller, or a test, can choose another budget.

### 3. Planning is outside the transactions; each batch reads again

Before the first transaction `run_bar_factors` reads the manifest and the held digests to choose
the days and group them. Each batch's transaction reads both again, restricted to its days: a day
another process wrote meanwhile is skipped, and a retry after a conflict re-reads what the other
writer committed, as before. Each row records the snapshot of the transaction that wrote it.
The budget is applied when the run plans its batches, from the bar counts the manifest holds then:
a day re-exported larger before its batch runs can push that batch over the budget, and a day
listed meanwhile waits for the next run.

### 4. A batch commits on its own

A later batch that fails (a damaged day, a refused commit) leaves the batches before it committed.
The next run chooses the days that remain, because the held digests of the written days now
match. A day is still replaced whole in one transaction.

## Alternatives Rejected

- **A memory limit on DuckDB.** It spills to disk or fails; it does not bound a transaction by a
  batch of days.
- **Batching inside the one SQL.** The statement is what holds the memory.
- **One day per batch.** A year at 1,000 instruments would be 250 commits where a few batches of
  the budget do.

## Risks / Trade-offs

- A backfill is no longer all or nothing: an earlier batch stays when a later one fails. A rerun
  completes it and the earlier days keep their rows and pins.
- A backfill adds one catalog snapshot per batch.
