# Design: Hook Timing Structured Evidence

---

## Decision

Treat hook timing evidence files as a narrow structured special case.

For each approved hook timing file, `skill-scan` reads JSONL lines and emits `evaluate` meta-skill
evidence only when a parsed JSON object has top-level `budget_exceeded` equal to boolean `true`.
Invalid lines, nested diagnostic fields, string values, or false values stay silent.

The hook timing files do not go through the generic text-token evidence scanner. Other evidence
files may still use prose such as `timing budget exceeded` or `feedback loop latency`.

---

## Rationale

This follows the existing boundary:

- Hook runtime owns telemetry production.
- Skill evidence mining owns classification.
- Chronicle facts are parsed as structured facts when the chronicle has structure.

The change avoids a new schema dependency and keeps the behavior bounded to the two existing hook
timing JSONL files.

---

## Validation

- Focused tests for true overrun rows, false rows, and nested diagnostic tokens.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec validation and archive checks.
- Changed-scope policy.
