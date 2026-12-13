# Proposal: Bind Archive Lake To The Tests Its Export And Reconciliation Already Pass

## Why

`openspec/specs/archive-lake/spec.md` states eleven requirements over seventeen scenarios, and none
is bound: no scenario carries an `- Acceptance:` line, and `archive-lake` is not in `BOUND`. The
archive suite already exercises fifteen of the scenarios — the export's staging and verification,
the manifest, reconciliation and quarantine, the writer lock, the encoding's hard cases, and the
example's settings — but the spec cannot be refused by any of it, so a clause can lose its assertion
and the proof stays green.

Two scenarios have no test that observes their THEN. No test refuses a partition whose order columns
do not identify its rows; no test reads the exported archive with Hive partitioning to prove the
partition column is a date and that a date filter returns only that day.

## What Changes

- All seventeen scenarios gain an `- Acceptance:` line naming the test or tests that falsify them;
  every requirement keeps its text unchanged.
- **ADD** two tests in `tests/unit/di_effect_data/io/storage/archive/`:
  - a source that refuses a day whose order is not a key makes the export fail naming the day, with
    no partition and no manifest written;
  - an exported archive read with `hive_partitioning = true` types the partition column as a date
    and returns only the filtered day's rows.
- Add `archive-lake` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `archive-lake`: every scenario gains an acceptance line naming its tests; no requirement text or
  scenario changes.

## Impact

- `openspec/specs/archive-lake/spec.md`: seventeen acceptance lines, no text change.
- `tests/unit/di_effect_data/io/storage/archive/test_export.py`: two tests added.
- `tests/unit/repository/test_spec_acceptance.py`: one entry added to `BOUND`.

Out of scope: changing the export, reconciliation, encoding, manifest or the example; the new tests
observe the behaviour that exists and would fail if it changed.
