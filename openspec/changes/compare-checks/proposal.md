# Proposal: Falsification Veto and the Flip Guard in the Two-Source Compare

## Why

DR-0059, kept by DR-0060, says compare runs six checks, that cross-table falsification may veto
but never derive a value, and that a flip guard compares a new publish against the last published
verdict. `compare_sources` runs the decimal field comparison, the missing-key check and the gate;
it accepts no falsification finding and its passing verdicts can change a published winner without
any guard.

## What Changes

- **Falsification veto.** `compare_sources` accepts `falsifications`, findings from another table
  that name a `pk`. A finding on a key in the partition blocks the gate with reason `falsified`
  and is reported on the result. It never derives a value and adds no difference row. A finding on
  another partition's key does not block. A finding without a non-empty `pk` is refused.
- **Flip guard.** When a compare would pass and a verdict would change the winner of a key
  relative to the last published verdict, the gate blocks with reason `flip`, no verdict is
  published and the flipped keys are reported. A real observation, a vendor claim that arrived
  after the last published verdict and wins by priority, is not a flip.
- **Documentation.** The data-platform guide describes the veto and the guard.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the requirements `Cross-Table Falsification Vetoes The Compare` and `The
Flip Guard Compares Against The Last Published Verdict`.

## Impact

- `packages/di-effect-data/src/di_effect_data/contract/compare.py`
- `tests/unit/di_effect_data/contract/test_compare_checks.py`
- `docs/guides/data-platform/domain-and-contract.md`

Out of scope: coverage registration, the lag window, the check-write snapshot lock, the contract's
flip threshold and the named release for an oversized change set, rule replay, and any storage or
publication step.
