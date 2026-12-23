# Tasks

## 1. Falsification veto and flip guard

- [x] 1.1 Extend `compare_sources` with the `falsifications` veto and the flip guard against the
      last published verdict, and report `CompareResult.falsifications` and `CompareResult.flips`.
      Done when the veto blocks on a partition key, derives nothing, ignores another partition and
      refuses a finding without a `pk`, and the guard blocks a changed winner except a later vendor
      observation.
- [x] 1.2 Add unit tests in `tests/unit/di_effect_data/contract/test_compare_checks.py` for the veto, the
      other-partition finding, the refused finding, the flip block, the later observation and an
      unchanged winner. Done when those tests pass.

## 2. Specification and documentation

- [x] 2.1 Write the `data-platform` delta adding the two requirements for the veto and the flip
      guard. Done when `openspec validate compare-checks --strict` and
      `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 2.2 State the veto and the guard in `docs/guides/data-platform/domain-and-contract.md`.
      Done when the guide names `falsifications`, `falsified`, `flips` and `flip`.
