# Design: Compare Coverage Registration and the Lag Window

## Context

`di_effect_data.contract.compare.compare_sources` compares two sources' corrected views at one
knowledge cutoff. DR-0059 says compare runs six checks: decimal recomputation, coverage
registration, the lag window, cross-table falsification, the flip guard and the check-write
snapshot lock. The compare now runs decimal recomputation, the falsification veto and the flip
guard with the contract's thresholds and a named release. Coverage is three-way (no coverage, no
event, abnormal missing) and the lag window is the allowed difference between the two sides'
knowledge cutoffs.

## Goals / Non-Goals

**Goals:** add the coverage classification and the lag window check to the compare, refuse an
unreadable lag window at contract validation, and cover both with falsifiable tests and a spec
delta.

**Non-Goals:** contract-declared replacements for expected unknowns, isolation records and their
pending deadlines, classifying a missing key as "not yet arrived within the lag window", the
check-write snapshot lock, rule replay, and any storage or publication step.

## Decisions

### 1. Coverage is classified three ways and reported only when not covered

`compare_sources` takes `coverage`, a keyword-only mapping with `registered` (the coverage
denominator, required) and optional `no_event` (registered no-event records). Both are iterables
of non-empty text keys. A coverage that is not a mapping, or whose `registered` or `no_event` is
not an iterable of keys, raises `TypeError`; a key that is not non-empty text, an unknown key of
the mapping, a missing `registered` or a no-event key outside `registered` raises `ValueError`.
The partition is the union of `registered` and the keys present on either side's view, masked
rows included, so a key whose rows are all masked is still covered.

- A key present on either side's view is `covered` when registered and `no_coverage` otherwise.
- A registered key with no row on either side is `no_event` when a no-event record names it and
  `abnormal_missing` otherwise.

`CompareResult.coverage` reports the keys that are not `covered` as `{"pk", "state"}` rows sorted
by key, because those are the three-way findings; a covered key is the ordinary case. An
`abnormal_missing` key blocks the gate with reason `abnormal_missing`; `no_coverage` and
`no_event` are expected unknowns, hold the gate at unknown with their reason, and never count as
pass. Without `coverage` the check does not run, so existing callers keep their results.

### 2. The lag window compares the two sides' latest knowledge

The contract's `window.lag_window` is a duration written as a positive integer and a unit `s`,
`m`, `h`, `d` or `w` (for example `1d`, `2h`, `30m`); `validate_dataset_contract` refuses any
other text, and a duration too large for a `timedelta` reads as unreadable. When the contract
declares a window and both sides have rows at `as_of`, each side's knowledge cutoff is the
latest `known_from` among that side's claims known at `as_of`, base, derived and correction
claims included, so a correction advances its side's cutoff.
The compare reports `CompareResult.lag_window` as `{"left_cutoff", "right_cutoff", "allowed",
"within"}` where `allowed` is the lag window text as declared, and blocks the gate with reason
`lag_window` when the difference between the two cutoffs is greater than the duration. A side
with no rows already gives `source_missing`; the check is then skipped and `lag_window` is
`None`. A contract without a `window` skips the check.

Alternative rejected: measuring the lag window from the run's scheduling time, because DR-0059
states it is the difference between the two sides' knowledge cutoffs and not a scheduling offset.

### 3. Gate order is unchanged

`abnormal_missing` and `lag_window` join the blocking reasons; `no_coverage` and `no_event` join
the unknown reasons. A block still outranks an unknown, and the flip guard still runs only on a
would-pass compare.

## Risks / Trade-offs

- A registered key that has not arrived yet is `abnormal_missing` and blocks at once; the
  contract-declared replacement and the pending deadline inside the lag window are out of scope,
  so an expected-unknown key cannot yet pass.
- The lag window reads each side's latest `known_from`; a side whose rows are all old is judged
  by its latest row, not by a declared cutoff.

## Migration Plan

No migration: callers pass no `coverage`, and a contract without a `window` or with a duration
such as `1d` keeps its behaviour.
