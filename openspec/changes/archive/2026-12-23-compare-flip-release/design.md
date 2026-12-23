# Design: Compare Flip Threshold and Named Release

## Context

`compare_sources` compares two sources' corrected views at one knowledge cutoff and returns the
gate, difference rows and verdicts. Its flip guard compares a passing compare's winners with the
last published verdict and blocks every flip with reason `flip`, because the contract's flip
threshold and the named release for an oversized change set were left out of the previous
Change. The dataset contract validates the `gate` section for `blocking_scope` and
`fail_closed` only. DR-0059 gives the gate a flip threshold and a large-batch threshold, and
requires a named release for an oversized change set.

## Goals / Non-Goals

### Goals

- Let the contract allow a bounded number of flips through `gate.flip_threshold`.
- Block a change set larger than `gate.large_batch_threshold` with reason `release_required`.
- Let a named release approval record cover the flip count and the oversized change set, and
  record it on the result and the compare evidence row.

### Non-Goals

- Coverage registration, the lag window, the check-write snapshot lock, rule replay, and any
  storage or publication step.
- Checking the release against an approval store: the caller passes the record it holds.
- Waivers: an exception outside the contract with an owner and expiry.

## Decisions

- **`flip_threshold` defaults to 0 and `large_batch_threshold` to no limit.** A contract that
  omits them keeps the previous behaviour: every flip blocks and the change set size is not
  limited.
- **The change set counts flips and new keys.** A key whose candidate winner differs from the
  last published verdict counts, and so does a key with no published verdict; a key whose
  winner is unchanged does not. A flip above `flip_threshold` adds reason `flip`; a change set
  above `large_batch_threshold` adds reason `release_required`. Both can apply at once.
- **A named release is an approval record with three non-empty text fields.** `id`,
  `approver` and `released_at`; any missing or empty field raises `ValueError`, also when the
  compare would block for another reason, because an invalid record is a caller error. When
  the thresholds would block, the release lets the passing compare publish its verdicts; the
  flips stay reported on `flips`, and the release row is reported on `CompareResult.release`
  and named in the compare evidence row. A release passed when nothing exceeded a threshold is
  recorded on neither.
- **The thresholds are read from the contract where the flip guard runs.** Invalid threshold
  values raise `ValueError` if they reach `compare_sources` without validation; the contract
  validation reports the same rule earlier.

## Risks / Trade-offs

- **A release is trusted.** The module records the approval record the caller passes and does
  not verify its signature or approver authority; verification belongs to the publication
  step.
- **Existing results gain a field.** `CompareResult.release` is `None` unless a release let a
  passing compare past a threshold.
