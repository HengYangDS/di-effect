# research-factors Specification

## Purpose

Define the research lake's daily bar factors job: which archive days it may read, what each factor
row records about its source, when a day is recomputed, and what two overlapping runs leave behind,
so that a factor read at any snapshot can be traced to verified bars and a factor version.

## Requirements

### Requirement: Factors are derived only from verified archive days

The daily bar factors job SHALL read only the days the archive's manifest lists. Before it derives a
day, it MUST check that day's files against the manifest with the archive's own partition check, and
a day that fails the check MUST fail the run before the run writes anything.

#### Scenario: A damaged listed day refuses the run

- **WHEN** a listed day's file is altered after it was published, and the job runs
- **THEN** the run fails naming the day, and the factor dataset and the catalog's snapshots are
  unchanged

#### Scenario: An unlisted day is not read

- **WHEN** the archive holds files for a day its manifest does not list
- **THEN** the factor dataset holds no row for that day

### Requirement: Each factor row records what it was derived from

Each factor row SHALL hold its day, its instrument, the factors of that instrument on that day, the
checksum the manifest lists for that day, and the factor version that computed it.

#### Scenario: A derived day carries its source and version

- **WHEN** the job derives a day
- **THEN** every row of that day holds the manifest's checksum for the day and the job's factor
  version

### Requirement: A day is recomputed only when its source or the factor version changed

A run SHALL write exactly the listed days whose recorded checksum or factor version differs from the
manifest's checksum and the job's version, replacing each such day whole. A run with no such day
MUST write nothing and add no snapshot.

#### Scenario: A new day is written alone

- **WHEN** the archive lists one more day than the factor dataset holds, and the job runs
- **THEN** the run writes only that day, and every other day keeps its rows

#### Scenario: A new factor version recomputes every day, and the old one stays readable

- **WHEN** the job runs with a new factor version
- **THEN** every listed day holds rows of the new version only, and a read pinned to the snapshot
  before that run returns the earlier version's rows

#### Scenario: An unchanged archive adds no snapshot

- **WHEN** the job runs again with no change to the archive or the version
- **THEN** it writes no row, and the catalog's snapshot count is unchanged

### Requirement: Overlapping runs leave each day once

Two runs of the job that overlap, from any two processes, SHALL both complete, and afterwards every
day MUST hold exactly one row per instrument.

#### Scenario: Two processes derive the same new day together

- **WHEN** two processes run the job's work for the same new day and both reach their commit
  together
- **THEN** both succeed, one of them on its second attempt, and the day holds each instrument once

### Requirement: The job runs daily and reads its places from the environment

The job SHALL be scheduled once a day after the archive's reconciliation. It SHALL read the archive
root, the catalog connection and the data directory from the environment when a run starts, so the
code location loads without them, and a missing one MUST fail the run naming its variable.

#### Scenario: The code location loads without the settings

- **WHEN** the examples' Dagster code location is loaded with none of the job's variables set
- **THEN** it holds the job and its daily schedule

#### Scenario: A missing setting is named

- **WHEN** a run starts without one of the job's variables
- **THEN** the run fails naming that variable
