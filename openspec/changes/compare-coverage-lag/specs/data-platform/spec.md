## ADDED Requirements

### Requirement: Coverage Is Classified Three Ways

The compare MUST classify each key of the partition against the registered coverage: a key
present on either side's view is covered when registered and has no coverage otherwise; a
registered key with no row is a registered no-event record or abnormal missing. Abnormal missing
MUST block the gate at once; no coverage and no event MUST hold it at unknown. A coverage that is
not a mapping of registered keys or names a key it cannot use MUST be refused.

#### Scenario: a covered partition passes

- GIVEN a passing compare whose keys the registered coverage names and both views carry
- WHEN the compare runs with the coverage
- THEN the gate MUST be pass and the coverage findings MUST be empty
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_covered_partition_passes

#### Scenario: a key with no coverage holds the gate at unknown

- GIVEN a compare whose views carry a key the registered coverage does not name
- WHEN the compare runs with the coverage
- THEN the gate MUST be unknown with reason `no_coverage` and the key MUST be reported as
  `no_coverage`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_key_with_no_coverage_holds_the_gate_at_unknown

#### Scenario: a registered no-event key holds the gate at unknown

- GIVEN a registered key with a no-event record and no row on either side
- WHEN the compare runs with the coverage
- THEN the gate MUST be unknown with reason `no_event` and the key MUST be reported as `no_event`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_registered_no_event_key_holds_the_gate_at_unknown

#### Scenario: an expected key with no row is abnormal missing

- GIVEN a registered key with no row on either side and no no-event record
- WHEN the compare runs with the coverage
- THEN the gate MUST be block with reason `abnormal_missing` and the key MUST be reported as
  `abnormal_missing`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_an_expected_key_with_no_row_is_abnormal_missing

#### Scenario: a registered key on one side only is covered

- GIVEN a registered key present on one side's view only, or a key whose rows are masked
- WHEN the compare runs with the coverage
- THEN the key MUST be covered and MUST NOT be reported as a coverage finding
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_registered_key_on_one_side_only_is_covered,
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_masked_key_is_still_covered

#### Scenario: a malformed coverage is refused

- GIVEN a coverage that is not a mapping, a key that is not non-empty text, an unknown key, or
  a no-event key that is not registered
- WHEN the compare runs with it
- THEN a non-mapping or non-iterable coverage MUST be refused with `TypeError` and the rest with
  `ValueError`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_malformed_coverage_is_refused

### Requirement: The Lag Window Bounds The Two Sides' Knowledge Cutoffs

When the contract declares `window.lag_window`, a duration of a positive integer and a unit
`s`, `m`, `h`, `d` or `w`, the compare MUST read each side's knowledge cutoff as the latest
`known_from` among that side's claims at the cutoff, corrections included, and MUST block the
gate with reason `lag_window` when the two cutoffs differ by more than the window. The contract
validation MUST refuse a lag window that is not such a duration.

#### Scenario: a lag within the window passes

- GIVEN a passing compare whose two sides' latest knowledge differs by no more than the window
- WHEN the compare runs
- THEN the gate MUST be pass and the lag window report MUST say the window held
- AND a lag equal to the window MUST pass
- AND a side with no rows MUST skip the check
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_lag_within_the_window_passes,
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_lag_equal_to_the_window_passes,
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_missing_side_skips_the_lag_window

#### Scenario: a correction advances a side's cutoff

- GIVEN a side whose only later knowledge is a correction published at a later cutoff
- WHEN the compare runs with the lag window
- THEN that side's cutoff MUST be the correction's `known_from`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_correction_advances_the_side_cutoff,
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_masked_row_counts_toward_the_side_cutoff

#### Scenario: a lag beyond the window blocks

- GIVEN a compare whose two sides' latest knowledge differs by more than the window
- WHEN the compare runs
- THEN the gate MUST be block with reason `lag_window` and the report MUST name both cutoffs
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_a_lag_beyond_the_window_blocks

#### Scenario: an unreadable lag window is refused

- GIVEN a contract whose `window.lag_window` is not a duration
- WHEN the contract is validated or the compare runs
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_coverage.py::test_an_unreadable_lag_window_is_refused,
  tests/unit/di_effect_data/contract/test_dataset.py::test_an_unreadable_lag_window_is_reported
