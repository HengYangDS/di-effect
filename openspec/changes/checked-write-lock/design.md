# Design: Lock a Write to the Snapshot Its Check Read

## Context

`run_ducklake_transaction` runs a read and a write in one transaction and tries again when DuckLake
refuses the commit for a conflict. DuckLake detects conflicts per table and by kind of change. A
compare reads claims and writes verdicts, which are different tables, so nothing refuses a verdict
whose claims changed after they were read. The archived design of
`2026-12-18-dolphindb-ducklake-fusion-record` lists the check-write snapshot lock as the sixth
compare check.

## Goals / Non-Goals

**Goals:** a write that commits only when the tables its check read are the same at the commit,
proved with competing processes.

**Non-Goals:** a table of published verdicts; the controlled writer and its lease; tables in a
second catalog; changing the existing writers.

## Decisions

### 1. The caller names the tables and the snapshot

The check reads its tables at one snapshot, which a run manifest's cut already records.
`run_checked_write` takes that snapshot and the `namespace.table` names. The last published
verdicts are an input of the flip guard, so the verdict table is one of the checked tables too.
Tables are compared before the work runs, so the work may write to a checked table.

### 2. Unchanged means no changed row and no changed definition

Inside the write's transaction, at its snapshot `now`:

- every snapshot from the check's to `now` is still listed; when one has expired, the comparison
  cannot be made and the write is refused;
- they all carry one `schema_version`, so no table was created, altered, dropped or renamed;
- `ducklake_table_changes` returns no row for any named table over those snapshots.

The change feed takes the namespace, so `raw.bars` and `curated.bars` stay apart, and merging or
flushing files is not a change. The change record of a snapshot names only a table id, which no
public function maps to a namespace, so it is not used. The definition test covers the whole
catalog, so a new schema, table, view or comment anywhere also asks for a new check. A
`mode="replace"` write counts too, because it is a `CREATE OR REPLACE TABLE`; the lakehouse writers
replace partitions instead and do not. This errs on the safe side: the check runs again.

### 3. The commit takes the next snapshot or none

DuckLake numbers snapshots in order under a primary key. A commit that finds its number taken is
retried, by default up to ten times, after a test for logical conflicts that does not know what the
transaction read. With `ducklake_max_retry_count` at 0 the commit is refused instead. The write
therefore commits as the very next snapshot after the one it compared at, and no change can lie in
between. A refused commit starts a new transaction that compares again, so another table's commit
costs an attempt and a checked table's commit raises `StaleCheckError`. Between attempts the write
waits as DuckLake would have, 100 ms growing by half each time, because a SQLite catalog also
refuses while another process holds its lock.

Two processes competed for 45 seconds on one Postgres catalog, one changing the claims, the other
checking and publishing. Without the lock 116 of 1,344 published verdicts were stale. With it none
of 780 was, and 119 stale writes were refused; the median write took 12.3 ms instead of 4.8 ms.
This is one run on one host. It does not settle candidate C2 of the fusion record, whose
experiment asks for 1,000 barrier repeats and a 100,000-row difference.

The setting is made for the connection's session. DuckLake reads a session value before the
instance's, so setting the instance's would leave the lock open on a connection that has its own,
and two checked writes on one instance would restore over each other. Afterwards the session value
is put back, or reset when there was none. The write first opens and closes a transaction, so a
connection that already holds one is refused before the setting changes.

### 4. A stale check is the caller's to answer

`StaleCheckError` is not retried inside, because a retry must run the check again (DR-0059). The
attempts inside repeat only the write, on tables proved equal to what the check read.

### 5. Survey

`tool-survey` was run on 2026-12-23 for this and listed nothing that covers it. DuckLake's
documentation offers conflict rules per table and the retry setting used here, and no way to
declare a read.

## Alternatives Rejected

- **A zero-row `DELETE` on each checked table.** DuckLake then refuses a concurrent insert or
  update, but a concurrent delete, altered column or dropped table still commits a stale verdict
  (measured on both catalogs).
- **Comparing after the commit.** It finds a stale verdict only once readers can see it.
- **An advisory lock taken by every writer.** It holds only when each writer takes it; one that
  does not would go unseen.

## Risks / Trade-offs

- In a catalog with a commit every fraction of a second, a slow write can lose every attempt and
  fails naming their number. Keep the work small: compute before, write inside. The default of ten
  attempts equals DuckLake's own retry count.
- The single writer with a lease stays the rule for mutable tables. This lock does not replace it;
  it refuses the stale write that a lost lease would let through.
- Expiry while a write is open frees a snapshot number. A change to a checked table that was
  followed by another commit and then expired did not let the write through on SQLite or Postgres
  in one trial each. Expiry is off, and its keep window must stay longer than any write.
- It proves the tables of one catalog. A snapshot number of another catalog cannot be told apart. Inputs in a second catalog need a lock of their own.

## Migration Plan

None. No existing caller changes.
