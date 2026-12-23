# Tasks

## 1. Rules on the knowledge axis

- [x] 1.1 Add `contract/arbitration.py` and let `compare_sources` apply the rule in force at
      `rules_as_of`. Done when an earlier cutoff gives the earlier rule and verdict, a cutoff
      before the first rule is unknown, and a later `rules_as_of` is refused.
- [x] 1.2 Validate `known_from` and unique rules in `validate_dataset_contract`. Done when an
      unreadable time, a shared `known_from` and a repeated `rule_version` are each reported.
- [x] 1.3 Name `rules_as_of` and `rule_version` in the compare evidence. Done when two replays of
      one cutoff have different references.

## 2. Specification and documentation

- [x] 2.1 Write the `data-platform` delta. Done when
      `openspec validate compare-rule-replay --strict` and
      `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 2.2 Describe rule versions and the replay in
      `docs/guides/data-platform/domain-and-contract.md`. Done when the guide names
      `rules_as_of`, `known_from` on a rule and `no_rule`.
