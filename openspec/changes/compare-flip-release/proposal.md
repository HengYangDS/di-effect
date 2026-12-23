# Proposal: Compare Flip Threshold and Named Release

## Why

DR-0059 (kept by DR-0060) gives the dataset contract's `gate` a flip threshold and a
large-batch threshold, and requires a named release for an oversized change set. The compare's
flip guard currently blocks every flip: a rule change that reorders arbitration candidates
cannot be published, and an oversized change set has no release path.

## What Changes

- **Thresholds in the contract gate.** `gate` accepts optional `flip_threshold` (default 0)
  and `large_batch_threshold` non-negative integers; validation refuses any other value.
- **A named release.** `compare_sources` accepts an optional `release` approval record naming
  `id`, `approver` and `released_at`. A flip count above `flip_threshold` blocks with reason
  `flip`; a change set above `large_batch_threshold` blocks with reason `release_required`.
  A named release covering them lets the passing compare publish its verdicts and is recorded
  on the result and the compare evidence row.
- **Change set.** Keys whose candidate winner differs from the last published verdict count
  toward the change set; a key with no published verdict counts as changed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: restates the flip guard requirement with the contract's thresholds and the
  named release.

## Impact

- `packages/di-effect-data/src/di_effect_data/contract/compare.py`
- `packages/di-effect-data/src/di_effect_data/contract/dataset.py`
- `tests/unit/di_effect_data/contract/test_compare_release.py`, `test_dataset.py`
- `docs/guides/data-platform/domain-and-contract.md`

Out of scope: coverage registration, the lag window, the check-write snapshot lock, rule
replay, and any storage or publication step.
