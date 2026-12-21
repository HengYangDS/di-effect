## REMOVED Requirements

### Requirement: Factors are derived only from verified archive days

**Reason**: The archive lake is frozen read-only and accepts no new export; the exported bars now
live in the lake's curated namespace and are verified against the export manifest. The added
requirement "Factors are derived only from verified lake days" replaces it.

**Migration**: The job reads `curated.bars` and `lake_export_manifest` through the DuckLake
catalog instead of the archive's Parquet files; `ResearchSettings` drops its archive root and
`DI_EFFECT_ARCHIVE_ROOT`.

### Requirement: Each factor row records what it was derived from

**Reason**: The source of a factor row is now the lake export manifest's latest revision of the
day and its fingerprint, not the archive manifest's checksum. The added requirement "Each factor
row records its lake source" replaces it.

**Migration**: Factor rows record `source_revision` and `source_fingerprint`. The earlier factor
table in the catalog's main schema is derived data, is not read by the new job, and may be
dropped.

### Requirement: A day is recomputed only when its source or the factor version changed

**Reason**: The source's identity is the latest export manifest revision and fingerprint of the
lake table. The added requirement "A day is recomputed only when its lake source or the factor
version changed" replaces it.

**Migration**: The job compares recorded source revision, source fingerprint and factor version
with the manifest and the job's version.

### Requirement: The job runs daily and reads its places from the environment

**Reason**: The job now reads only the DuckLake catalog and data path from the environment and
runs after the lake export. The added requirement "The job runs daily after the lake export and
reads its places from the environment" replaces it.

**Migration**: The schedule stays daily at 02:00 UTC, after the lake export at 00:30; the archive
root variable is no longer read.

## ADDED Requirements

### Requirement: Factors are derived only from verified lake days

The daily bar factors job SHALL read only the days the lake export manifest lists for the curated
bars table. Before it derives a day, it MUST compare that day's lake rows' stamp with the
manifest's latest revision stamp for the day, and a mismatch MUST fail the run before it writes
anything.

#### Scenario: A damaged listed day refuses the run

- **WHEN** a listed day the job derives has its lake rows altered after they were exported, and the
  job runs
- **THEN** the run fails naming the day, and the factor dataset and the catalog's snapshots are
  unchanged
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_a_damaged_listed_day_refuses_the_run

#### Scenario: An unlisted day is not read

- **WHEN** the curated table holds rows for a day the export manifest does not list
- **THEN** the factor dataset holds no row for that day
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_an_unlisted_lake_day_is_not_read

### Requirement: Each factor row records its lake source

Each factor row SHALL hold its day, its instrument, the factors of that instrument on that day,
the export manifest revision the day was derived from, that revision's fingerprint, and the
factor version that computed it.

#### Scenario: A derived day carries its source and version

- **WHEN** the job derives a day
- **THEN** every row of that day holds the manifest's latest revision and fingerprint for the day
  and the job's factor version
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_the_job_creates_updates_and_time_travels_a_factor_dataset

### Requirement: A day is recomputed only when its lake source or the factor version changed

A run SHALL write exactly the listed days whose recorded source revision, source fingerprint or
factor version differs from the manifest's latest revision and the job's version, replacing each
such day whole. A run with no such day MUST write nothing and add no snapshot.

#### Scenario: A new day is written alone

- **WHEN** the lake export manifest lists one more day than the factor dataset holds, and the job
  runs
- **THEN** the run writes only that day, and every other day keeps its rows
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot

#### Scenario: A new factor version recomputes every day, and the old one stays readable

- **WHEN** the job runs with a new factor version
- **THEN** every listed day holds rows of the new version only, and a read pinned to the snapshot
  before that run returns the earlier version's rows
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_the_job_creates_updates_and_time_travels_a_factor_dataset

#### Scenario: An unchanged lake adds no snapshot

- **WHEN** the job runs again with no change to the lake export or the version
- **THEN** it writes no row, and the catalog's snapshot count is unchanged
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot

### Requirement: The job runs daily after the lake export and reads its places from the environment

The job SHALL be scheduled once a day after the lake export. It SHALL read the catalog connection
and the data directory from the environment when a run starts, so the code location loads without
them, and a missing one MUST fail the run naming its variable.

#### Scenario: The code location loads without the settings

- **WHEN** the examples' Dagster code location is loaded with none of the job's variables set
- **THEN** it holds the job and its daily schedule
- Acceptance:
  tests/integration/examples/test_dagster_code_location.py::test_the_research_code_location_loads_without_the_job_settings,
  tests/integration/examples/test_dagster_code_location.py::test_the_code_location_loads_with_its_jobs_schedules_and_sensor

#### Scenario: A missing setting is named

- **WHEN** a run starts without one of the job's variables
- **THEN** the run fails naming that variable
- Acceptance:
  tests/unit/examples/test_research_pipelines.py::test_a_missing_setting_fails_naming_its_variable,
  tests/unit/examples/test_research_pipelines.py::test_the_step_reads_its_settings_when_it_runs
