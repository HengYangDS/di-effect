## MODIFIED Requirements

### Requirement: The Flip Guard Compares Against The Last Published Verdict

A passing compare whose verdict would change the winner of a key relative to the last published verdict MUST block with reason `flip` and publish no verdict, unless the contract's `gate.flip_threshold` allows that many flips or a named release covers them. A change set larger than `gate.large_batch_threshold` MUST block with reason `release_required` without a named release. A vendor observation that arrived after the last published verdict and won by priority MUST NOT be a flip.

#### Scenario: a flip against the last published verdict blocks

- GIVEN a passing compare, a contract with no flip threshold, and a last published verdict that named another winner for a key
- WHEN the compare runs with that previous verdict and the new winner is not a later vendor observation
- THEN the gate MUST be block with reason `flip`, no verdict MUST be published and the flipped key MUST be reported
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_flip_against_the_last_published_verdict_blocks

#### Scenario: a later vendor observation is not a flip

- GIVEN a passing compare whose new winner is a vendor claim that arrived after the last published verdict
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

#### Scenario: a flip within the contract's threshold publishes

- GIVEN a contract whose `gate.flip_threshold` is 1 and a passing compare with one flipped key
- WHEN the compare runs with the last published verdict
- THEN the gate MUST be pass, the verdicts MUST be published and the flip MUST be reported
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_release.py::test_a_flip_within_the_contract_threshold_publishes

#### Scenario: a change set above the large-batch threshold needs a release

- GIVEN a contract whose `gate.large_batch_threshold` is 1 and a passing compare whose change set is larger, with flips within `flip_threshold`
- WHEN the compare runs without a release
- THEN the gate MUST be block with reason `release_required` and no verdict MUST be published
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_release.py::test_an_oversized_change_set_needs_a_named_release

#### Scenario: a named release publishes past the thresholds

- GIVEN a passing compare that exceeds `flip_threshold` or `large_batch_threshold`
- WHEN the compare runs with a named release naming its id, approver and release time
- THEN the gate MUST be pass, the verdicts MUST be published, the flips MUST be reported and the release MUST be reported on the result
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_release.py::test_a_named_release_publishes_past_the_thresholds

#### Scenario: an incomplete release is refused

- GIVEN a named release missing its id, approver or release time, or naming it empty
- WHEN the compare runs with that release
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_release.py::test_an_incomplete_release_is_refused

#### Scenario: the contract refuses an invalid gate threshold

- GIVEN a contract whose `gate.flip_threshold` or `gate.large_batch_threshold` is negative, a boolean or not an integer
- WHEN the contract is validated
- THEN the report MUST name the refused value
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_an_invalid_gate_threshold
