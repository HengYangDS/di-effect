## ADDED Requirements

### Requirement: Cross-Table Falsification Vetoes The Compare

A cross-table falsification finding that names a key present on either side's view MUST veto the
compare, block the gate and derive no value. A finding for another key MUST NOT block, and a
finding without a key MUST be refused.

#### Scenario: a cross-table falsification vetoes the gate and derives nothing

- GIVEN a compare that would pass and a falsification finding naming a key in its partition
- WHEN the compare runs with the finding
- THEN the gate MUST be block with reason `falsified`, the finding MUST be reported, and no
  difference row and no verdict MUST be produced
- AND a finding naming a key outside the partition MUST leave the gate at pass
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_cross_table_falsification_vetoes_the_gate_and_derives_nothing,
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_falsification_for_another_partition_does_not_block

#### Scenario: a falsification finding must name a key

- GIVEN a falsification finding with no `pk`
- WHEN the compare runs
- THEN it MUST refuse the finding with `ValueError`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_falsification_finding_without_a_key_is_refused

### Requirement: The Flip Guard Compares Against The Last Published Verdict

A passing compare whose verdict would change the winner of a key relative to the last published
verdict MUST block with reason `flip` and publish no verdict. A vendor observation that arrived
after the last published verdict and won by priority MUST NOT be a flip.

#### Scenario: a flip against the last published verdict blocks

- GIVEN a passing compare and a last published verdict that named another winner for a key
- WHEN the compare runs with that previous verdict and the new winner is not a later vendor
  observation
- THEN the gate MUST be block with reason `flip`, no verdict MUST be published and the flipped
  key MUST be reported
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_flip_against_the_last_published_verdict_blocks

#### Scenario: a later vendor observation is not a flip

- GIVEN a passing compare whose new winner is a vendor claim that arrived after the last
  published verdict
- WHEN the compare runs with that previous verdict
- THEN the gate MUST be pass and the verdicts MUST be published
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_later_vendor_observation_is_not_a_flip

#### Scenario: an unchanged winner is not a flip

- GIVEN a passing compare and a last published verdict naming the same winner
- WHEN the compare runs with that previous verdict
- THEN the gate MUST be pass and the verdicts MUST be published
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_an_unchanged_winner_is_not_a_flip
