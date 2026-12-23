# Design: Falsification Veto and the Flip Guard in the Two-Source Compare

## Context

`di_effect_data.contract.compare.compare_sources` compares two sources' corrected views at one
knowledge cutoff and returns a `CompareResult` with the gate, the difference rows, the verdicts,
the conflicts, the issues and the reasons. DR-0059 (kept by DR-0060) states the quality-gate rules
it does not yet carry: cross-table falsification may veto a compare but never derive a value, and
a flip guard compares a new publish against the last published verdict; a real observation
arriving later wins by priority and is not a flip. The design of the fusion record lists both as
compare checks.

## Goals / Non-Goals

**Goals:** let a compare take falsification findings from another table as a veto only, and guard
a passing compare against silently changing the last published winner, with falsifiable tests and
a spec delta.

**Non-Goals:** coverage registration, the lag window, the check-write snapshot lock, the
contract's flip threshold and the named release for an oversized change set, rule replay, and any
storage or publication step.

## Decisions

### 1. Falsification is a veto input, not a source

`compare_sources` takes `falsifications`, a keyword-only iterable of mappings. Each finding names
a non-empty text `pk`; a finding without one raises `ValueError`, because a finding that names no
key cannot be matched or refused. Optional `table` and `reason` are kept as text and nothing else
is copied into the result, so a finding from another table never carries that table's raw values
or licence into this difference table.

A finding whose `pk` is present on either side's view, a masked row included, adds reason
`falsified`, blocks the gate and is reported on `CompareResult.falsifications` as
`{"pk", "table", "reason"}`. A finding for any other key belongs to another partition and is
ignored. Falsification never adds a difference row, never picks a winner and never produces a
verdict: a vetoed compare blocks and publishes none.

Alternative rejected: a falsification as a difference row, because that would imply this compare
derived something from it and would mix two tables' licences in one row.

### 2. The flip guard compares winners with the last published verdict

`previous_verdicts` is read once into the published verdicts of each key, so a one-shot iterator
cannot empty the guard. A published verdict is the latest row of `previous_verdicts` for the key
with `known_from` at or before `as_of` and `gate` `pass` (or absent). A flip is a key whose new verdict's `winner`
differs from that published verdict's `winner`. One change is not a flip: the new winner's row in
the corrected view is a vendor claim (`source_kind` `vendor`) whose `known_from` is later than
the published verdict's `known_from`, because a real observation arriving later wins by priority
and is not a flip.

The guard runs only on a compare that would pass, since a blocked or unknown compare publishes no
verdict. On any flip the gate becomes `block`, reason `flip` is added, no verdict is published,
and `CompareResult.flips` reports `{"pk", "previous_winner", "winner", "previous_verdict"}` for
each flipped key, where `previous_verdict` is the published verdict's id.

Alternative rejected: letting the guard pick the old winner, because a guard may veto and never
derive a value.

### 3. Both reports are bounded rows

`CompareResult` gains `falsifications` and `flips`, each a tuple of rows with the fields above.
The result keeps every existing field and the existing gate order: differences, conflicts and
issues block; a missing source or a pending correction holds the gate at unknown; otherwise the
compare passes, and the flip guard then either lets the verdicts stand or blocks them.

## Risks / Trade-offs

- A rule change that reorders the arbitration candidates is a flip and blocks until the next
  compare names a release; the named release and the contract's flip threshold are out of scope,
  so the guard blocks every flip for now.
- The guard trusts the `previous_verdicts` rows the caller passes as the last published verdicts;
  reading them from storage is a publication step outside this module.

## Migration Plan

No migration: existing callers pass no falsifications and no previous verdicts, so their results
are unchanged.
