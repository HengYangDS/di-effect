# Proposal: Compare Coverage Registration and the Lag Window

## Why

DR-0059 (kept by DR-0060) lists six compare checks. The compare now runs decimal recomputation,
the cross-table falsification veto, the flip guard with thresholds and a named release; it runs
neither coverage registration nor the lag window. DR-0059 also says coverage is three-way (no
coverage, no event, abnormal missing) and that a lag window is the allowed difference between
the two sides' knowledge cutoffs, not a scheduling offset.

## What Changes

- **Coverage registration.** `compare_sources` accepts `coverage`: a mapping of `registered`
  keys (the coverage denominator) and optional `no_event` keys (registered no-event records).
  Each key of the partition is classified: a key present on either side's view is `covered`
  when registered and `no_coverage` otherwise; a registered key with no row is `no_event` when a
  no-event record names it and `abnormal_missing` otherwise. `CompareResult.coverage` reports the
  keys that are not `covered`. An `abnormal_missing` key blocks the gate at once; `no_coverage`
  and `no_event` are expected unknowns and hold the gate at unknown.
- **Lag window.** When the contract declares `window.lag_window` (a duration such as `1d`, `2h`
  or `30m`), the compare reads each side's knowledge cutoff, the latest `known_from` in that
  side's corrected view at `as_of`, and blocks the gate with reason `lag_window` when the two
  cutoffs differ by more than the window. `CompareResult.lag_window` reports both cutoffs, the
  allowed duration and whether the window held. The contract validation refuses a lag window
  that is not such a duration.
- **Documentation.** The data-platform guide describes both checks.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the requirements `Coverage Is Classified Three Ways` and `The Lag Window
Bounds The Two Sides' Knowledge Cutoffs`.

## Impact

- `packages/di-effect-data/src/di_effect_data/contract/compare.py`,
  `contract/compare_checks.py`
- `packages/di-effect-data/src/di_effect_data/contract/dataset.py`
- `tests/unit/di_effect_data/contract/test_compare_coverage.py`, `test_dataset.py`
- `docs/guides/data-platform/domain-and-contract.md`

Out of scope: contract-declared replacements for expected unknowns, isolation records and their
pending deadlines, the "not yet arrived within the lag window" classification of a missing key,
the check-write snapshot lock, rule replay, and any storage or publication step.
