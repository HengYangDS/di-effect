# Proposal: Replay a Compare Under the Rules Known at Its Cutoff

## Why

DR-0059 (kept by DR-0060) makes arbitration rules versioned data on a second knowledge axis: a
rule change gets a new `known_from`, an earlier cutoff reads the earlier rules, and `rules_as_of`
follows the knowledge cutoff by default. The run manifest already records `rules_as_of`, but
`compare_sources` always applies the first rule in the contract. After a rule change, rerunning an
earlier cutoff applies the new rule, so an old compare cannot be reproduced.

## What Changes

- **Rules carry their knowledge time.** An arbitration rule may declare `known_from`; a rule
  without one is known from the start. The contract validation refuses an unreadable `known_from`
  and two rules that share a `known_from` or a `rule_version`.
- **The compare applies the rule in force.** `compare_sources` accepts `rules_as_of`, which
  defaults to `as_of`, and applies the rule with the latest `known_from` at or before it. A
  `rules_as_of` later than `as_of` is refused. When no rule is known yet, the gate is held at
  unknown with reason `no_rule`.
- **Evidence.** The compare evidence row names `rules_as_of` and the rule version applied.
- **Documentation.** The data-platform guide describes rule versions and the replay.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the requirement `Arbitration Rules Follow The Knowledge Cutoff`.

## Impact

- New `packages/di-effect-data/src/di_effect_data/contract/arbitration.py`; `compare.py` and
  `dataset.py` beside it.
- New `tests/unit/di_effect_data/contract/test_compare_rules.py`; `test_dataset.py`.
- `docs/guides/data-platform/domain-and-contract.md`.

A contract with several rules and no `known_from` was accepted and only its first rule was used;
it is now refused.

Out of scope: rules per field or field group, versions of comparators, coverage or gate
thresholds, the approval record of a rule change, and any storage or publication step.
