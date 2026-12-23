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
  tests/unit/di_effect_data/contract/test_compare_rules.py::test_an_earlier_cutoff_replays_the_earlier_rule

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
