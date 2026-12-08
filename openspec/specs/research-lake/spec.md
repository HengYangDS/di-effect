# research-lake Specification

## Purpose

Define the research zone's dataset contract: what a research dataset promises about its history, its
concurrent writers, and its files, so that a backtest can pin the exact state it ran on and two
overlapping jobs cannot produce one plausible wrong answer.

## Requirements

### Requirement: Snapshot-pinned reads

A research dataset SHALL expose an ordered history of snapshots, and a read SHALL resolve either the
current snapshot or a named earlier one. A read pinned to a snapshot MUST return the state as of that
snapshot, unaffected by any write made after it.

#### Scenario: An earlier snapshot is unchanged by a later write

- **WHEN** a dataset is written, then updated, and then read pinned to the first snapshot
- **THEN** the read returns the values as of the first write, not the updated values

#### Scenario: A snapshot can be named by time

- **WHEN** a caller pins a read to the wall-clock time recorded for a snapshot
- **THEN** the read resolves the same state as pinning that snapshot by its identifier

#### Scenario: An unknown snapshot is refused

- **WHEN** a read pins a snapshot identifier that the dataset does not have
- **THEN** the read fails with an error naming the identifier, and returns no rows

### Requirement: Write conflicts are refused, never silently lost

When two writers modify the same dataset concurrently, at most one SHALL commit. The other MUST fail
with an error that names the conflict, and MUST leave the dataset exactly as the successful writer left
it, with no partially applied rows.

#### Scenario: A concurrent update of the same rows is refused

- **WHEN** two independent processes each open a transaction that rewrites the same rows and both
  attempt to commit
- **THEN** one commit succeeds, the other fails with a conflict error, and every row shows the
  successful writer's values

#### Scenario: A refused transaction leaves no residue

- **WHEN** a transaction is refused at commit
- **THEN** the dataset's row count and snapshot count are unchanged by that transaction

#### Scenario: Concurrent inserts both survive

- **WHEN** two independent processes each insert distinct rows and both commit
- **THEN** both rows are present, because an insert adds state rather than rewriting it

### Requirement: Data files outlive the catalog

A dataset's data SHALL be stored as ordinary columnar files in a declared directory, readable by an
engine that knows nothing of the catalog. A reader MUST NOT infer a dataset's row count from the number
or presence of those files, because a small dataset may be held inside the catalog itself.

#### Scenario: A file is readable without the catalog

- **WHEN** a dataset large enough to be written as files is read directly from its declared directory
  by an engine given only the file path
- **THEN** the rows are returned without consulting the catalog

#### Scenario: A small dataset has no files

- **WHEN** a dataset small enough to be held inside the catalog is inspected
- **THEN** it has no data files, and its rows are still readable through the catalog

### Requirement: Schema evolution preserves earlier snapshots

Adding a column to a dataset SHALL leave every earlier snapshot readable with the schema it had when it
was written.

#### Scenario: An old snapshot keeps its original columns

- **WHEN** a column is added and a read is pinned to a snapshot taken before the addition
- **THEN** the read succeeds and does not expose the added column as a value

### Requirement: The catalog is configuration

The catalog connection, the data directory and the dataset name SHALL be supplied by configuration. No
host, path, database name or credential may be compiled into the behaviour.

#### Scenario: A second catalog is reachable without a code change

- **WHEN** the same operation runs against a dataset parameterised with a different catalog and data
  directory
- **THEN** it succeeds against that catalog, with no source change
