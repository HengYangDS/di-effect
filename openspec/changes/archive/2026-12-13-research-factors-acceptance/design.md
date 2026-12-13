# Design: Bind Research Factors To The Job Its Tests Already Run

## Context

The capability owns the research lake's daily bar factors job: `examples/data_platform/research/
pipeline.py` derives factors from the archive's listed days, `run_bar_factors` opens the catalog and
runs the work through the retrying transaction, and `examples/data_platform/research/_projections.py`
exposes the pipeline as Dagster definitions. The acceptance in
`tests/integration/examples/test_research_factor_job.py` runs the real job against a real archive and
catalog in the `ducklake` session; the Dagster code location is loaded in
`tests/integration/examples/test_dagster_code_location.py`.

Eight of the nine scenarios are already observed by those tests. The ninth — the code location loads
with none of the job's settings and holds the job and its daily schedule — has no test that removes
the settings or reads the schedule's time.

## Goals / Non-Goals

Goals:

- Every scenario names at least one test that fails when its THEN is broken.
- No requirement text or scenario changes; the capability gains acceptance lines and one test.
- `research-factors` joins `BOUND`.

Non-goals:

- Changing the job, the archive checks, the factor formulas, or the schedules.
- Splitting every scenario into its own test; a test may bind more than one scenario when its
  assertions cover each THEN.

## The map

| Requirement | Scenario | Tests |
| --- | --- | --- |
| Factors are derived only from verified archive days | A damaged listed day refuses the run | `test_research_factor_job.py::test_a_damaged_listed_day_refuses_the_run` |
| | An unlisted day is not read | `test_research_factor_job.py::test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot` |
| Each factor row records what it was derived from | A derived day carries its source and version | `test_research_factor_job.py::test_the_job_creates_updates_and_time_travels_a_factor_dataset` |
| A day is recomputed only when its source or the factor version changed | A new day is written alone | `test_research_factor_job.py::test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot` |
| | A new factor version recomputes every day, and the old one stays readable | `test_research_factor_job.py::test_the_job_creates_updates_and_time_travels_a_factor_dataset` |
| | An unchanged archive adds no snapshot | `test_research_factor_job.py::test_a_new_day_is_written_alone_and_an_idle_run_adds_no_snapshot` |
| Overlapping runs leave each day once | Two processes derive the same new day together | `test_research_factor_job.py::test_two_processes_deriving_the_same_new_day_leave_it_once` |
| The job runs daily and reads its places from the environment | The code location loads without the settings | `test_dagster_code_location.py::test_the_research_code_location_loads_without_the_job_settings`, `test_dagster_code_location.py::test_the_code_location_loads_with_its_jobs_schedules_and_sensor` |
| | A missing setting is named | `tests/unit/examples/test_research_pipelines.py::test_a_missing_setting_fails_naming_its_variable`, `tests/unit/examples/test_research_pipelines.py::test_the_step_reads_its_settings_when_it_runs` |

## Decisions

### D1 The new test removes the settings and reads both schedules

The scenario says the location loads "with none of the job's variables set" and holds the job and
its daily schedule. The test runs a fresh interpreter with `DI_EFFECT_ARCHIVE_ROOT`,
`DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` removed from its environment; the child
imports the repository and prints the job and schedule names, and the test asserts them. A fresh
process is used because an earlier test in the same module may already have imported the pipeline,
so popping one module from `sys.modules` would not prove the import ran without the settings.

The requirement also says the job is scheduled after the archive's reconciliation. The test asserts
the schedule is daily and compares the two schedules' first two cron fields: the factor run's minute
of the day must be later than the reconcile run's. A change that moved the factor job before
reconciliation fails, and so does one that drops the schedule. The example's exact hour is asserted
by `test_the_pipeline_compiles_with_its_daily_schedule`, not here.

### D2 The unlisted-day scenario stays inside the new-day test

That test copies the files of a day the manifest does not list and asserts no row holds it. The
assertion is the scenario's THEN, and the day is written in the same run that exposes the unlisted
directory, so splitting it would repeat the archive and catalog setup without testing anything new.
The acceptance line names the test, and the test's comment names the unlisted day.

### D3 No product change

Every new assertion observes wiring that exists. The mutations below show which one fails when the
wiring changes; a failure is the intended signal, not a reason to weaken the test.

## Risks / Trade-offs

- The new test runs a fresh interpreter whose environment lacks the three variables, so no earlier
  import in the test process can satisfy the load; a child that reads a setting fails the test.
  The child also prints nothing on failure, so the assertion reports its stderr.
- The relation between the two crons is asserted from the schedule objects; a future intentional
  reordering of the archive and factor jobs must change the spec's sentence as well as this test.
- The test needs Dagster installed, as the existing code-location tests do; the `tests` session
  installs the test group.

## Mutation plan

Each mutation is applied alone and reverted; the test named for it must fail.

- Skip the archive's partition check before deriving a day.
- Read a day the manifest does not list.
- Drop the source checksum from each factor row.
- Recompute every listed day regardless of its recorded checksum and version.
- Append new-version rows instead of replacing the day.
- Not applicable as an overlap mutation: the overlap test's children call `run_ducklake_transaction`
  directly, so removing the retry from `run_bar_factors` never reaches them. The retry itself is
  mutated under `research-lake`; the job-side mutation that reaches the overlap test is the
  append-instead-of-replace one above.
- Move the factor schedule before the reconcile schedule.
- Read the settings when the code location is imported.
- Drop the schedule from the research projection.
