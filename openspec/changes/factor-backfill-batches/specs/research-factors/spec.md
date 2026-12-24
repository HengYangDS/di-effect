## ADDED Requirements

### Requirement: A long backfill is derived in batches of bounded size

The job SHALL group the days a run writes into batches whose curated bars fit a budget, and derive
and write each batch in its own transaction, so that one transaction holds no more than one batch.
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

## MODIFIED Requirements

### Requirement: A day is recomputed only when its source digest or the factor version changed

A run SHALL write exactly the listed days whose recorded source digest or factor version
differs from the manifest's latest revision fingerprint for the day and the job's version,
replacing each such day whole in one transaction of its batch. An advanced catalog snapshot that leaves a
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
