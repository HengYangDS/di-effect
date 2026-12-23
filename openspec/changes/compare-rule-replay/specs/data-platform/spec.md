## ADDED Requirements

### Requirement: Arbitration Rules Follow The Knowledge Cutoff

The compare MUST apply the arbitration rule with the latest `known_from` at or before
`rules_as_of`, which defaults to the compare's cutoff and MUST NOT be later than it. A rule without
`known_from` is known from the start. When no rule is known, the gate MUST NOT pass. Rules that
share a `known_from` or a `rule_version` MUST be refused.

#### Scenario: an earlier cutoff replays the earlier rule

- GIVEN a contract whose second rule became known after an earlier cutoff and names another winner
- WHEN the compare runs at the earlier cutoff and at the later one
- THEN the earlier run MUST give the first rule's winner and version, whatever the list order
- AND the later run MUST give the second rule's
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_an_earlier_cutoff_replays_the_earlier_rule,
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_the_latest_known_rule_is_in_force

#### Scenario: a later cutoff can be replayed under older rules

- GIVEN a compare at a later cutoff and a `rules_as_of` before the second rule became known
- WHEN the compare runs
- THEN the first rule MUST be applied and the evidence MUST name `rules_as_of` and its version
- AND its evidence reference MUST differ from the run under the current rules
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_later_cutoff_replays_under_older_rules

#### Scenario: rules from after the cutoff are refused

- GIVEN a `rules_as_of` later than the compare's cutoff
- WHEN the compare runs
- THEN it MUST be refused with `ValueError`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_rules_from_after_the_cutoff_are_refused

#### Scenario: a cutoff before the first rule is unknown

- GIVEN a contract whose only rule becomes known after the cutoff
- WHEN the compare runs
- THEN the gate MUST be unknown with reason `no_rule` and no verdict MUST be written
- AND a difference MUST still block
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_cutoff_before_the_first_rule_is_unknown,
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_difference_outranks_a_missing_rule

#### Scenario: a rule change that flips a winner needs a release

- GIVEN a published verdict and a new rule that names another winner on unchanged data
- WHEN the compare runs at the new cutoff
- THEN the gate MUST be block with reason `flip`, and MUST pass when a named release covers it
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_rule_change_that_flips_a_winner_needs_a_release

#### Scenario: rules without an order are refused

- GIVEN two rules that share a `known_from`, two undated rules, a repeated `rule_version` or an
  unreadable `known_from`
- WHEN the contract is validated
- THEN each MUST be reported, and a compare over rules without an order MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_rules_without_an_order,
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_compare_over_rules_without_an_order_is_refused

## MODIFIED Requirements

### Requirement: The Flip Guard Compares Against The Last Published Verdict

A passing compare whose verdict would change a key's winner relative to the last published verdict
MUST block with reason `flip`, unless `gate.flip_threshold` allows that many flips or a named
release covers them. A change set larger than `gate.large_batch_threshold` MUST block with reason
`release_required` without a named release. A vendor observation that arrived after that verdict
and won by priority under the same rule version MUST NOT be a flip.

#### Scenario: a flip against the last published verdict blocks

- GIVEN a passing compare, a contract with no flip threshold, and a last published verdict that named another winner for a key
- WHEN the compare runs with that previous verdict and the new winner is not a later vendor observation
- THEN the gate MUST be block with reason `flip`, no verdict MUST be published and the flipped key MUST be reported
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_checks.py::test_a_flip_against_the_last_published_verdict_blocks

#### Scenario: a later vendor observation is not a flip

- GIVEN a passing compare whose new winner is a vendor claim that arrived after the last published verdict, under the same rule version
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

#### Scenario: a rule change is a flip even when the vendors deliver again

- GIVEN a published verdict, a new rule naming another winner, and both vendors' rows delivered again after that verdict
- WHEN the compare runs at the new cutoff without a release
- THEN the gate MUST be block with reason `flip`
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_a_rule_change_flips_even_when_the_vendors_deliver_again
