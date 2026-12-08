# archive-lake Specification

## Purpose

Define the archive zone's dataset contract: what an archived copy of a warehouse dataset promises
about its completeness, its agreement with the warehouse, and its damage, so that a reader can tell a
verified partition from a half-written or corrupted one and a backtest never reads a copy nobody
checked.

## Requirements

### Requirement: A published partition carries the source's own digest

Every published partition SHALL be listed in the dataset's manifest with its row count, its
watermark, and a checksum over its rows, all three computed by the source engine. A second engine
recomputing them over the published files MUST obtain the same three values.

#### Scenario: An exported partition reconciles

- **WHEN** a partition is exported from the warehouse and the archive is then reconciled with DuckDB
- **THEN** the manifest lists the partition with the warehouse's row count, watermark and checksum,
  and the reconciliation finds no difference

### Requirement: The canonical encoding is pinned and engine-independent

The manifest SHALL name the encoding and the column kinds its checksum was computed with. Two
engines encoding the same row under that encoding MUST produce the same text, including for a value
that is a rounding tie at its declared scale, a timestamp with a sub-second part, a null, an empty
string, and a string outside ASCII. A file MUST keep the declared type of each column, also when the
column holds a null.

#### Scenario: A rounding tie encodes the same in both engines

- **WHEN** a double column declared at four decimals holds `0.03125`, and the partition is exported
  and reconciled
- **THEN** the warehouse's checksum and DuckDB's checksum are equal

#### Scenario: A sub-second timestamp encodes at its own resolution

- **WHEN** a millisecond timestamp column holds `09:30:00.123`
- **THEN** both engines encode it as the same count of milliseconds since the epoch

#### Scenario: A null keeps its column's type

- **WHEN** an integer column holds a null in the warehouse
- **THEN** the published file types the column as an integer, and both engines encode the null as an
  empty field

### Requirement: The canonical order is a key

A dataset's canonical order SHALL name columns whose values identify each row of a partition. An
export MUST refuse a partition in which two rows share an order key or an order column holds a null,
and MUST publish nothing for that run.

#### Scenario: A duplicate key is refused

- **WHEN** the warehouse holds two rows of one partition with the same values in every order column
- **THEN** the export fails naming the partition, and the archive and its manifest are unchanged

### Requirement: Nothing unverified becomes visible

An export SHALL stage every partition outside the published paths, recompute its digest over the
staged file with a second engine, and publish a partition only when that digest equals the source's.
The manifest MUST be written after every partition it names is in place. An export that fails at any
point before publishing MUST leave the published partitions and the manifest as they were.

#### Scenario: A failed export changes nothing

- **WHEN** an export fails while staging its second partition
- **THEN** the archive holds the same partitions with the same files, and the manifest is unchanged

#### Scenario: A staged file that disagrees is not published

- **WHEN** the digest recomputed over a staged file differs from the source's
- **THEN** the export fails naming the partition, and the archive and its manifest are unchanged

### Requirement: Re-export is idempotent and never rewrites a published partition

Exporting the same partitions again from an unchanged source SHALL leave the archive in the same
state: the same files, and a manifest whose bytes are equal to the previous one. An export MUST NOT
rewrite a partition the manifest lists; when the source's digest of a listed partition differs from
the manifest's, the export MUST refuse naming the partition and publish nothing.

#### Scenario: A repeated export yields the same manifest

- **WHEN** a partition is exported twice from an unchanged warehouse
- **THEN** the second manifest is byte for byte equal to the first, and the partition's files are
  unchanged

#### Scenario: A changed warehouse partition is refused

- **WHEN** a listed partition gains a row in the warehouse and is exported again
- **THEN** the export fails naming the partition, and the archive and its manifest are unchanged

### Requirement: Only closed partitions are exported

An export SHALL take from its caller the last partition the warehouse has closed, and MUST NOT export
a partition after it. Without a named partition list, an export SHALL export every closed partition
the source holds and the manifest does not list.

#### Scenario: Today's partition is left for a later run

- **WHEN** the warehouse holds yesterday's and today's partitions and the export is told that
  yesterday is the last closed one
- **THEN** yesterday's partition is published and today's is neither published nor listed

### Requirement: Reconciliation recomputes every listed partition with a second engine

Reconciliation SHALL recompute the row count, watermark and checksum of every partition the manifest
lists, with an engine other than the one that wrote its files, and compare them and the listed
files with the manifest. It MUST report the archive as unclean when any listed partition is
missing, unreadable or different, and MUST refuse an archive that has no manifest.

#### Scenario: An untouched archive is clean

- **WHEN** an exported archive is reconciled without any change to its files
- **THEN** the reconciliation reports every listed partition as checked and the archive as clean

#### Scenario: A missing partition is reported

- **WHEN** the manifest lists a partition whose directory does not exist
- **THEN** the reconciliation reports the partition as missing and the archive as unclean

### Requirement: A disagreeing partition is quarantined and unlisted

A partition that reconciliation reports SHALL be removed from the manifest, and its files, when
present, MUST be moved out of the published paths. Every other partition and its manifest entry
MUST stay in place, so that the next export writes the reported partition again.

#### Scenario: A corrupted file is caught and quarantined

- **WHEN** bytes of a published file are overwritten and the archive is reconciled
- **THEN** the reconciliation reports that partition, moves it out of the published paths, removes
  it from the manifest, reports the archive as unclean, and leaves the other partitions where they
  were

#### Scenario: The next export repairs a quarantined partition

- **WHEN** a partition has been quarantined and the export runs again over an unchanged warehouse
- **THEN** the export publishes the partition again, and the next reconciliation reports the
  archive as clean

### Requirement: One writer per dataset

An export or a reconciliation SHALL hold the dataset exclusively while it runs. A second one started
while the first holds the dataset MUST refuse without changing the archive.

#### Scenario: A concurrent export is refused

- **WHEN** an export starts while another holds the same dataset
- **THEN** it fails saying the dataset is held, and the archive and its manifest are unchanged

### Requirement: Partition paths use ISO dates

A partition's directory SHALL be named `<partition column>=<yyyy-MM-dd>`, so that a reader with Hive
partitioning types the partition column as a date and prunes by it.

#### Scenario: The partition column reads back as a date

- **WHEN** the archive is read with Hive partitioning and filtered on one date
- **THEN** the partition column has the date type, and only that date's rows are returned

### Requirement: The archive is configuration

The archive's root and the source's endpoint and credentials SHALL come from the caller. No path,
host, port or credential MAY be compiled into the storage module or the source.

#### Scenario: The example takes its endpoints from the environment

- **WHEN** the example's settings are read with the warehouse endpoint and the archive root unset
- **THEN** reading them fails naming the missing variable, instead of falling back to a built-in
  value
