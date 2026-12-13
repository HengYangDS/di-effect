# Proposal: Bind Research Factors To The Job Its Tests Already Run

## Why

`openspec/specs/research-factors/spec.md` states five requirements over nine scenarios, and none is
bound: no scenario carries an `- Acceptance:` line, and `research-factors` is not in `BOUND`. The
research factor job's acceptance already exercises eight of the scenarios against a real archive and
catalog, but the spec cannot be refused by those tests, so a clause can lose its assertion and the
proof stays green.

One scenario has no test that observes its THEN: the examples' Dagster code location is loaded with
none of the job's settings, and it must hold the job and its daily schedule. The existing code-location
test imports the repository, but it neither removes the settings before the import nor asserts the
schedule's time; the requirement's "after the archive's reconciliation" is unasserted anywhere.

## What Changes

- All nine scenarios gain an `- Acceptance:` line naming the test or tests that falsify them; every
  requirement keeps its text unchanged.
- **ADD** one test in `tests/integration/examples/test_dagster_code_location.py`: with
  `DI_EFFECT_ARCHIVE_ROOT`, `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` deleted, the
  repository loads in a fresh interpreter and holds `research_bar_factors` with a daily schedule
  later in the day than `archive_bars_reconcile_schedule`; the example's exact hours are asserted by
  the unit schedule test.
- Add `research-factors` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-factors`: every scenario gains an acceptance line naming its tests; no requirement text
  or scenario changes.

## Impact

- `openspec/specs/research-factors/spec.md`: nine acceptance lines, no text change.
- `tests/integration/examples/test_dagster_code_location.py`: one test added.
- `tests/unit/repository/test_spec_acceptance.py`: one entry added to `BOUND`.

Out of scope: changing the research job, the archive checks, the factor computation, or the
schedules; the new test observes the wiring that exists and would fail if it changed.
