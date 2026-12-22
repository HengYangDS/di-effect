## REMOVED Requirements

### Requirement: Each factor row records its lake source

**Reason**: Factor rows now record the input pin vector the run read, the day's source digest
and the factor version; the added requirement "Each factor row records its input pin and source
digest" replaces it.

**Migration**: The factor dataset declaration replaces `source_revision` and
`source_fingerprint` with `source_catalog`, `source_snapshot` and `source_digest`. A table of
the earlier shape is derived data the job does not read and cannot write; drop it, or write the
dataset under a new name, before the job runs.

### Requirement: A day is recomputed only when its lake source or the factor version changed

**Reason**: The recompute key is now the day's recorded source digest and the factor version;
the added requirement "A day is recomputed only when its source digest or the factor version
changed" replaces it.

**Migration**: A run recomputes each listed day whose recorded source digest or factor version
differs from the manifest's latest fingerprint for the day and the job's version.

## ADDED Requirements

### Requirement: Each factor row records its input pin and source digest

Each factor row SHALL hold its day, its instrument, the factors of that instrument on that day,
the input pin vector it was derived under, the source digest the export manifest records for
the day's latest revision, and the factor version that computed it. The input pin vector MUST
name the catalog the run read and the snapshot it read at.

#### Scenario: A derived day carries its input pin, digest and version

- **WHEN** the job derives a day
- **THEN** every row of that day holds the catalog and snapshot the run read, the manifest's
  latest fingerprint for the day and the job's factor version
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_the_job_creates_updates_and_time_travels_a_factor_dataset,
  tests/integration/examples/test_research_factor_job.py::test_factors_recompute_only_when_an_input_pin_changes

### Requirement: A day is recomputed only when its source digest or the factor version changed

A run SHALL write exactly the listed days whose recorded source digest or factor version
differs from the manifest's latest revision fingerprint for the day and the job's version,
replacing each such day whole in one transaction. An advanced catalog snapshot that leaves a
listed day's source digest as it was, including the job's own earlier commit, MUST NOT
recompute that day, and a run with nothing to write MUST add no snapshot.

#### Scenario: A new day is written alone

- **WHEN** the lake export manifest lists one more day than the factor dataset holds, and the
  job runs
- **THEN** the run writes only that day, and every other day keeps its rows and its pin
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot,
  tests/integration/examples/test_research_factor_job.py::test_factors_recompute_only_when_an_input_pin_changes

#### Scenario: A new factor version recomputes every day, and the old one stays readable

- **WHEN** the job runs with a new factor version
- **THEN** every listed day holds rows of the new version only, and a read pinned to the
  snapshot before that run returns the earlier version's rows
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_the_job_creates_updates_and_time_travels_a_factor_dataset

#### Scenario: An unchanged lake adds no snapshot

- **WHEN** the job runs again with no change to the lake export or the version, or after a
  commit that leaves every listed day's digest as it was
- **THEN** it writes no row, and the catalog's snapshot count is unchanged
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot,
  tests/integration/examples/test_research_factor_job.py::test_factors_recompute_only_when_an_input_pin_changes
