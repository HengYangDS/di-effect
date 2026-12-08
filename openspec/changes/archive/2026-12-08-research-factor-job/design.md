# Design

## Context

See `proposal.md` for why and the two spec deltas for the obligations. This section holds the
constraints that shape the approach.

- The lakehouse design of 2026-12-07 (`build/evidence/platform-selection/`, local) sets the flow:
  research jobs read the archive lake in place with DuckDB and write the research lake; data flows
  one way. Its section 9 states phase 2's acceptance; section 4.3 records that a commit, not a
  statement, is where DuckLake refuses a conflict, and that pipelines must treat a refused commit
  as a retry.
- The storage module never opens a transaction (decision D5 of `ducklake-research-dataset`): a
  `BEGIN` inside a caller's transaction aborts it, and no DuckDB interface reports that state.
- Measured on 2026-12-08 with DuckDB 2.0.1, the `ducklake` extension and a Postgres 17.12 catalog,
  two OS processes that each `BEGIN`, read, write, meet at a barrier and `COMMIT`, at 3 rows per day
  (inlined in the catalog) and at 20,000 (written as Parquet), with the same outcome at both sizes:
  - both insert the same new day: both commit, and the day holds its rows twice;
  - both delete and re-insert the same existing day: one is refused;
  - one inserts a new day while the other deletes and re-inserts an old one: one is refused;
  - both replace the same small table with `CREATE OR REPLACE TABLE`, then insert the same new day:
    one is refused, and the day holds its rows once.
  - The refusal is `duckdb.TransactionException`, whose message reads `Failed to commit DuckLake
transaction.` on its first line and `Transaction conflict - …` on its second.
- DuckLake's conflict-resolution documentation (stable, read on 2026-12-08) states the rule behind
  these results: a snapshot that deletes from a table another snapshot inserted into is refused,
  and a `DELETE` that matches no row still counts as a delete for that check. Two snapshots that
  only insert into one table do not conflict.
- The archive's manifest lists a day only after its file read back to the warehouse's digest, and
  reconciliation runs at 01:30 UTC and unlists a day that no longer agrees. A listed day can still
  be damaged between that check and a read.

## Goals / Non-Goals

**Goals:**

- A daily research job whose output is pinned to verified inputs and can be read as of any earlier
  run.
- Overlapping runs, from any two processes, leave each day once and lose nothing.
- The retry and the partition replacement live with the module that knows DuckLake's semantics, so
  the next derived job does not rediscover them.

**Non-Goals:**

- A production catalog, its provisioning and its credentials.
- Publishing factors into DolphinDB, the one reverse flow the design allows.
- A general framework for derived datasets; the seam is the two module operations, and this job is
  their only caller.

## Decisions

### D1 — The job reads only listed days, and checks each against the manifest before using it

The job reads the manifest with the archive package's own reader and derives only the days it
lists. Before using a day, it runs the check reconciliation runs on each listed partition (every
listed file present at its listed size, and the digest DuckDB recomputes over them equal to the
manifest's), and refuses the run on any finding. A factor row records the source checksum it was
derived from, so the record is only true if the files were read as listed; one extra scan of the
days being written is the price.

The check is reconciliation's private `_finding` today. It becomes the archive package's public
`partition_finding`, used by both, so the two can never disagree about what a sound partition is.

A day that leaves the manifest, as a quarantined day does until it is exported again, keeps its
factor rows: they were derived from the day while it agreed with the manifest, and a re-export of an
unchanged day publishes the same checksum.

### D2 — A day is written when its source checksum or the factor version changed

The job compares, for each listed day, the archive's checksum and the job's factor version with the
pair recorded in the dataset, and writes exactly the days where they differ, including days the
dataset does not hold yet. An unchanged day is not rewritten, so its rows keep the snapshot in which
they were written, and a run with nothing to do writes nothing and adds no snapshot.

Raising the factor version recomputes every listed day in one run: that is the update the phase's
acceptance names, and the earlier version stays readable by pinning an earlier snapshot.

### D3 — One transaction per run, serialised by its own delete

A run reads what the dataset holds, derives the chosen days, and replaces them, deleting those days
before inserting their rows, all in one transaction. By the rule above, of two overlapping runs that
write any day of the dataset DuckLake refuses one commit, even when the day is new and the delete
matches nothing; the loser runs again from a fresh read and finds the days written. A run that
appended instead would commit beside the other, and the day would hold its rows twice. The first
run creates the dataset; two first runs both create it, which DuckLake also refuses for one.

Alternatives considered:

- A head record that every run replaces. It was this design's first form; the delete already
  serialises the runs, and the two-process test passes with the head record removed, so it would be
  a second dataset with no obligation of its own.
- Orchestrator concurrency limits. They hold only for runs the orchestrator starts; a researcher's
  backfill from a notebook is a second process the orchestrator never sees.
- A Postgres advisory lock. It binds the job to one catalog backend and needs a second connection
  beside DuckDB's.
- Recomputing every day in one `CREATE OR REPLACE TABLE`. Two such runs conflict as well, but the
  cost grows with the history instead of with the day, and every run rewrites rows that did not
  change.
- Appending and de-duplicating on read. Every reader would carry the writer's defect.

### D4 — The retry belongs to the storage module

`run_ducklake_transaction(connection, work, *, attempts=3)` issues `BEGIN`, calls `work`, and
issues `COMMIT`. When the commit is refused for a conflict, it calls `work` again from the start in
a new transaction, so the next attempt reads the state the winner left; after the last attempt it
raises `DuckLakeError` naming the number of attempts. A failure inside `work` rolls back and
propagates unchanged; a commit refused for another reason raises `DuckLakeError` at once. It
returns the work's value and the number of attempts.

DuckDB ends a transaction whose commit it refused: measured on 2026-12-08, a `ROLLBACK` after the
refusal fails with `cannot rollback - no transaction is active`, and the next `BEGIN` succeeds. The
runner therefore issues no rollback after a failed commit.

This does not reverse D5 of `ducklake-research-dataset`: the module's single-statement operations
still never open a transaction. This function exists to own one, and its contract says it must be
called on a connection that holds none; the risk D5 names is the same, stated where it applies.
A conflict is recognised as DuckDB's `TransactionException` whose message names a transaction
conflict, checked before the module's usual wrapping, which keeps only the first line.

### D5 — Replacing partitions refuses rows that belong elsewhere

`replace_ducklake_partitions(connection, dataset, data, *, column, values)` refuses data that holds
a row outside the named values, then deletes the named partitions' rows and appends the data, with
the values bound as parameters. It issues more than one statement, so its contract is that the
caller runs it inside a transaction, which `run_ducklake_transaction` provides.

### D6 — The factors are computed by DuckDB over the listed files

For each chosen day, one statement over that day's listed Parquet files yields one row per
instrument: return (the last close over the first open, less one), realised volatility (the square
root of the summed squared one-minute log returns), volume and amount (sums), VWAP (amount over
volume), and the z-score of the return across that day's instruments, with the day, the source
checksum and the factor version. DuckDB is the research zone's engine and reads the archive in
place, as the design's flow has it; the rows never pass through Python one by one.

### D7 — Acceptance runs the job's own work in two processes against a real catalog

An integration test builds an archive with the real export from a source in memory, then:

- runs the job (created), raises the version (updated) and reads the first state by snapshot (time
  travelled);
- adds a day, and checks that only that day is written and that a run with nothing to do adds no
  snapshot;
- damages a listed file, and checks that the run is refused and the dataset unchanged;
- starts two processes that each run the job's own work for a new day through
  `run_ducklake_transaction`, waiting for each other before committing, and checks that both
  succeed, that one needed a second attempt, and that the day holds each instrument once.

The test runs only when `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` name a catalog,
the same switch as the module's own tests, so the default proof stays offline. It was run against a
Postgres 17.12 catalog in a throwaway container before the proof.

`tool-survey` was run before the measurement script and before the new code. It found no deployed
Skill, library or market Skill, agent-native CLI or installed tool for measuring cross-process
conflicts against a DuckLake catalog, for retrying a refused DuckLake commit, or for deriving a
dataset from the archive. Dagster's step retry re-runs a whole step after any failure, including a
failed digest check, and covers no writer outside Dagster, so it does not replace D4. The
measurement script is run-local evidence, not repository code.

## Risks / Trade-offs

- **Every run of one dataset is serialised.** Two runs writing different days of the same dataset
  also conflict, because each deletes from the table the other inserts into. → Acceptable for a
  daily job; the loser's retry writes its days after the winner's.
- **The serialisation rests on DuckLake's documented conflict rule.** → The two-process acceptance
  test fails if a DuckLake release lets both runs commit. It runs only against a named catalog, so
  the repository's default proof skips it: a DuckDB or DuckLake upgrade is checked only when someone
  runs the test against a catalog, and nothing enforces that yet.
- **The digest check doubles the scan of the days being written.** → Only the days being written
  are scanned, typically one a day.
- **`replace_ducklake_partitions` outside a transaction is not atomic.** → Its contract says so, and
  its only caller runs it inside `run_ducklake_transaction`.
- **Three attempts may not suffice under heavy contention.** → The count is an argument; the run
  fails loudly rather than reporting success.
