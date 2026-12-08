# Proposal

## Why

Phase 2 of the lakehouse design of 2026-12-07 is accepted when one factor dataset is created,
updated and time-travelled by a real research job, from two DuckDB processes. The research zone's
storage module exists, and the archive lake publishes verified daily bars, but no job joins them: no
research dataset is derived from the archive, and nothing in the repository writes a derived dataset
safely when two runs overlap.

That last point is a defect waiting for its first caller. Measured on 2026-12-08 against a Postgres
catalog, two transactions that each insert the same new day both commit, so a day written by two
overlapping runs holds its rows twice; DuckLake has no key to refuse it. A transaction that also
rewrites a row the other rewrites is refused at commit, with `TransactionException: … Transaction
conflict`. A derived job therefore needs a write that the catalog can refuse, and a retry when it is
refused.

## What Changes

- The storage module `di_effect_data.io.storage.ducklake` gains two operations:
  `run_ducklake_transaction`, which runs a caller's read-and-write in one transaction and runs it
  again from a fresh read when the commit is refused for a conflict, a bounded number of times; and
  `replace_ducklake_partitions`, which makes the named partitions of a dataset hold exactly the
  given rows.
- A research example, `examples/data_platform/research/`, declares the daily bar factors job: it
  reads the archive lake's published bars, checks each day's files against the manifest's digest,
  derives one row per instrument and day (return, realised volatility, volume, amount, VWAP and a
  cross-sectional z-score) with the day's source checksum and the factor version, and writes the
  days whose source or version changed. A run replaces each day it writes, deleting before it
  inserts, which DuckLake refuses for one of two overlapping runs; that run retries from a fresh
  read.
- The job is scheduled through the examples' Dagster code location at 02:00 UTC, after the
  archive's reconciliation.
- A guide section and the example's README describe the job and its settings.

## Capabilities

### New Capabilities

- `research-factors`: the daily bar factors job — what it reads, what each row records, when a day
  is recomputed, and what two overlapping runs leave behind.

### Modified Capabilities

- `research-lake`: two new requirements: a refused commit is retried from a fresh read, and the
  partitions a writer names are replaced whole.

## Impact

- `packages/di-effect-data`: two functions and one result type in `io/storage/ducklake.py`, and
  their unit tests; the archive's per-partition check, private to reconciliation today, becomes
  public so the job runs the same check.
- `examples/data_platform/research/` (new), the Dagster code location, the example catalog, and an
  integration test that runs only when a DuckLake catalog is named in the environment.
- `docs/guides/data-platform/ducklake-research-zone.md`: a section on the job.
- No dependency is added; no public API changes or is removed. Breaking changes: none.
- Out of scope: provisioning a production Postgres catalog; publishing factors back into DolphinDB;
  late corrections of the archive, which never rewrites a published partition.
