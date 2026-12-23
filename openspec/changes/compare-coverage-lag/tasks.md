# Tasks

## 1. Coverage registration and lag window

- [x] 1.1 Add the `coverage` input and the three-way classification to `compare_sources`, with
      `CompareResult.coverage` and the `abnormal_missing`, `no_coverage` and `no_event` reasons.
      Done when a covered key passes, an unregistered key holds the gate at unknown, a no-event
      key holds it at unknown, an expected key with no row blocks, and a malformed coverage is
      refused.
- [x] 1.2 Add the lag window check reading each side's latest `known_from` against
      `window.lag_window`, with `CompareResult.lag_window` and reason `lag_window`; validate the
      duration text in `validate_dataset_contract`. Done when a difference within the window
      passes, a difference beyond it blocks, and an unreadable duration is refused.
- [x] 1.3 Add unit tests in `tests/unit/di_effect_data/contract/test_compare_coverage.py` and
      `test_dataset.py`. Done when those tests pass.

## 2. Specification and documentation

- [x] 2.1 Write the `data-platform` delta adding the two requirements. Done when
      `openspec validate compare-coverage-lag --strict` and
      `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 2.2 State the coverage and lag window checks in
      `docs/guides/data-platform/domain-and-contract.md`. Done when the guide names `coverage`,
      `lag_window`, `no_coverage`, `no_event`, `abnormal_missing` and `lag_window`.
