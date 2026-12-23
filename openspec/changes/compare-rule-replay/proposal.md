# Proposal: Replay a Compare Under the Rules Known at Its Cutoff

## Why

DR-0059 (kept by DR-0060) makes arbitration rules versioned data, and its drafting default lets
rule versions form a second knowledge axis that follows k. The design it records
(`openspec/changes/archive/2026-12-18-dolphindb-ducklake-fusion-record/design.md`) spells that
out: a rule change gives a new `known_from`, an old k reads old rules, and `rules_as_of` follows
k by default. The run manifest already records `rules_as_of`, but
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
- **A rule change is always a flip.** The flip guard's exemption for a later vendor observation
  now holds only under the rule version of the last published verdict, so a changed rule cannot
  change a winner without the threshold or a named release.
- **Evidence.** The compare evidence row names `rules_as_of` and the rule version applied.
- **Documentation.** The data-platform guide describes rule versions and the replay.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the requirement `Arbitration Rules Follow The Knowledge Cutoff` and
  limits the later-observation exemption in `The Flip Guard Compares Against The Last Published
Verdict` to one rule version.

## Impact

- New `packages/di-effect-data/src/di_effect_data/contract/arbitration.py`; `compare.py` and
  `dataset.py` beside it.
- New `tests/unit/di_effect_data/contract/test_compare_rules.py`; `test_dataset.py`.
- `docs/guides/data-platform/domain-and-contract.md`.

A contract with several rules and no `known_from` was accepted and only its first rule was used;
it is now refused. The compare reads the rules before it compares, so an unusable arbitration
list raises even when a difference would have blocked; before, it raised only on a pass.

Out of scope: rules per field or field group, versions of comparators, coverage or gate
thresholds, the approval record of a rule change, and any storage or publication step.
