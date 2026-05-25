# Design: Hook Timing Skill Evidence Detail

---

## Decision

Extend the existing hook timing structured-evidence path with detail preservation.

For approved hook timing JSONL files, the scanner will still classify only the latest parseable row
with top-level `budget_exceeded=true` as `candidate:meta:evaluate`. When that row also contains
string `budget_violations`, the scanner will attach those strings as source detail and include them
in the evidence summary.

The task projection layer will copy `source_details` through without interpreting it.

---

## Rationale

This keeps ownership simple:

- Hook runtime owns telemetry shape.
- Skill evidence mining owns bounded classification and detail preservation.
- Skill task projection owns lossless handoff into actionable task rows.

The change does not create a stage taxonomy inside skills. It only preserves the already-emitted
structured fact so the next human or agent can decide whether the residual is a skill, proof,
scanner, policy, or runtime issue.

---

## Validation

- Focused tests for hook timing detail extraction and task projection preservation.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec validation and archive checks.
- Changed-scope policy.
