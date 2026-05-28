# Design

## Decision

Extend the existing read-only storage audit row with one stable tail-window posture field:

- `row_limited`: the audit reached the configured row window.
- `byte_limited`: the file is larger than the configured byte limit and the audit did not reach the
  row window.
- `complete_file`: the file is smaller than the configured byte limit and did not reach the row
  window.

The field is emitted for large known bounded streams and projection candidates. Small routine
streams keep the current compact shape so ordinary appends do not create avoidable tracked artifact
drift.

## Reuse

- Reuse `tail_jsonl_lines(...)` and the existing row+byte bounded sampling.
- Reuse the current storage audit report and opportunity candidate logic.
- Reuse focused storage audit tests; do not add a storage registry or parser dependency.

## Tradeoffs

The report still avoids exact sampled row counts and byte counts for known bounded streams. Exact
counters are useful for unclassified projection candidates because they are actionable owner
follow-up, but they would make known-stream artifacts noisy. The enum gives enough decision signal
to see whether discovery is constrained by byte windows without turning runtime evidence growth into
ordinary drift.
