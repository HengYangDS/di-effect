# research-factors Specification

## Purpose

Define the research lake's daily bar factors job: which archive days it may read, what each factor
row records about its source, when a day is recomputed, and what two overlapping runs leave behind,
so that a factor read at any snapshot can be traced to verified bars and a factor version.

## Requirements

### Requirement: Overlapping runs leave each day once

Two runs of the job that overlap, from any two processes, SHALL both complete, and afterwards every
day MUST hold exactly one row per instrument.

#### Scenario: Two processes derive the same new day together

- **WHEN** two processes run the job's work for the same new day and both reach their commit
  together
- **THEN** both succeed, one of them on its second attempt, and the day holds each instrument once
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_two_processes_deriving_the_same_new_day_leave_it_once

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
replacing each such day whole in the transaction of its batch. An advanced catalog snapshot that leaves a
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

### Requirement: A long backfill is derived in batches of bounded size

The job SHALL group the days a run writes into batches whose curated bars fit a budget, and derive
and write each batch in its own transaction.
A day whose bars exceed the budget MUST run alone. A batch that fails MUST leave the batches
before it committed, and the next run MUST write only the days that remain. Each row MUST record
the snapshot of the transaction that wrote it.

#### Scenario: A backfill larger than the budget commits in batches

- **WHEN** a run writes more days than one batch of the budget holds
- **THEN** it adds one catalog snapshot per batch, every chosen day is written once, and each day's
  rows carry the snapshot of its own batch's transaction
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_a_backfill_over_more_bars_than_the_budget_commits_in_batches

#### Scenario: A day larger than the budget runs alone

- **WHEN** a chosen day holds more bars than the budget
- **THEN** it is written in a batch of its own and the run completes
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_a_day_larger_than_the_budget_runs_alone,
  tests/unit/examples/test_research_pipelines.py::test_the_chosen_days_are_grouped_into_batches_by_bars

#### Scenario: A failing batch keeps the batches before it

- **WHEN** a later batch holds a damaged day
- **THEN** the batches before it stay written, the run fails naming the day, and the next run after
  the day is restored writes only the days that remain
- Acceptance:
  tests/integration/examples/test_research_factor_job.py::test_a_failing_batch_keeps_the_batches_before_it

#### Scenario: A budget that is not a positive integer is refused

- **WHEN** the run is given a batch budget of zero, a negative number or a truth value
- **THEN** it fails before it reads the catalog
- Acceptance:
  tests/unit/examples/test_research_pipelines.py::test_a_batch_budget_must_be_a_positive_integer
