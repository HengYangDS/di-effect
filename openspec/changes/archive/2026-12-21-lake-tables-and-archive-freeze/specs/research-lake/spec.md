## ADDED Requirements

### Requirement: Lake tables live in policy namespaces

A lake table SHALL be declared in one of the closed set of namespaces: `raw` for ODS landing and
`curated` for exported history in the facts zone, and `research` for research-derived data. A
declaration MUST name its namespace from that set, and its table is created in that namespace's
schema. A namespace is not an authorization or retention boundary; the catalog is.

#### Scenario: A declared namespace outside the set is refused

- **WHEN** a lake table declaration names a namespace other than `raw`, `curated` or `research`
- **THEN** the declaration fails naming the namespace
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_dataset.py::test_a_namespace_outside_the_set_is_refused

#### Scenario: An exported table is created in the curated namespace

- **WHEN** an exported table is written for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_an_exported_table_is_created_in_the_curated_namespace

#### Scenario: A raw table is created in the raw namespace

- **WHEN** a raw ODS table is landed for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_raw_table_is_created_in_the_raw_namespace

#### Scenario: A research table is created in the research namespace

- **WHEN** a research-derived table is written for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_a_research_table_is_created_in_the_research_namespace

### Requirement: Each table has one writer

Exported history SHALL be written only by the exporter into a `curated` declaration, raw ODS only
by the raw landing into a `raw` declaration, and research-derived data only by partition
replacement into a `research` declaration. Each writer MUST refuse a declaration in another
namespace before it reads or writes the catalog.

#### Scenario: The exporter refuses a table outside curated

- **WHEN** the exporter is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_an_export_outside_the_curated_namespace_is_refused

#### Scenario: The raw landing refuses a table outside raw

- **WHEN** the raw landing is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_raw_landing_outside_the_raw_namespace_is_refused

#### Scenario: Research replacement refuses a table outside research

- **WHEN** research partition replacement is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_a_research_replacement_outside_the_research_namespace_is_refused

### Requirement: Raw ODS landing is idempotent per source fingerprint

The raw landing SHALL take one day's rows and the fingerprint of the landed source object, and in
one DuckLake transaction replace that day's partition and append a manifest revision carrying the
row count and the fingerprint. A landing whose fingerprint equals the latest revision's MUST
write nothing; a new fingerprint MUST append the next revision. Rows outside the day, no rows, or
an empty fingerprint MUST be refused.

#### Scenario: A day lands with its fingerprint

- **WHEN** a source object's rows for a day are landed
- **THEN** the raw table holds those rows and the manifest lists revision 1 with the row count and
  the fingerprint
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_day_lands_with_its_fingerprint,
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_a_raw_day_lands_once_per_fingerprint

#### Scenario: A repeated fingerprint writes nothing

- **WHEN** the object with the latest revision's fingerprint is landed again
- **THEN** no row is written, no manifest revision is added, and the day is unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_repeated_fingerprint_writes_nothing

#### Scenario: A new fingerprint appends the next revision and replaces the day

- **WHEN** an object with a new fingerprint is landed for a day that has a revision
- **THEN** the day holds only the new rows and the manifest lists the next revision with the new
  row count and fingerprint
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_new_fingerprint_appends_the_next_revision

#### Scenario: Invalid rows or a missing fingerprint are refused

- **WHEN** the landed rows include another day or no row, or the fingerprint is empty
- **THEN** the call fails and nothing is written
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_rows_outside_the_day_are_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_an_empty_day_or_fingerprint_is_refused

#### Scenario: Two landings of one object leave it once

- **WHEN** two processes land the same new fingerprint for one day at once
- **THEN** the day holds the object's rows once and the manifest lists one revision for it
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_two_landings_of_one_object_leave_it_once

### Requirement: The lake write discipline is set before every write

Before a lake writer commits, the catalog SHALL have row inlining off and expiry set to a long
global interval, because DuckLake has no per-table expiry. Every export or raw landing revision
MUST be recorded as an appended row of its table's manifest, so a snapshot's id is the cursor and
the backtrace pin.

#### Scenario: A writer sets inlining off and a long expiry

- **WHEN** the exporter, the raw landing or the research replacement writes a day
- **THEN** the catalog's inlining row limit is zero and its expiry is the long global interval
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_the_export_sets_the_catalog_options_and_partitions_the_table_once,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_the_landing_sets_the_write_discipline,
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_the_research_writer_sets_the_write_discipline

#### Scenario: A revision appends a manifest row

- **WHEN** an export or a raw landing adds a revision
- **THEN** the manifest holds the earlier revision rows unchanged and one appended row for the new
  revision
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_rows_added_to_a_closed_partition_are_appended_as_a_revision,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_new_fingerprint_appends_the_next_revision
