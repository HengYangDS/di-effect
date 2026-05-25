# Design: Skill Hook Timing Evidence

---

## Decision

Reuse hook timing JSONL as evidence input and keep classification narrow.

The scanner reads the two existing hook timing files when present:

- `var/reports/hooks/pre-commit.events.jsonl`
- `var/reports/hooks/pre-push.events.jsonl`

It does not parse the full hook schema. It treats the persisted JSON text token
`"budget_exceeded": true` as the bounded evidence marker and maps that to the existing `evaluate`
meta-skill family. Events with `"budget_exceeded": false` do not emit opportunities.

---

## Rationale

This keeps the change small and DRY:

- Hook code remains the timing authority.
- Skill opportunity mining remains the evidence classifier.
- The existing `evaluate` family remains the second-order bucket for trigger, proof, and feedback
  loop quality.

No new registry, taxonomy, or telemetry path is needed.

---

## Validation

- Focused skill-evidence tests for budget-overrun and non-overrun hook timing rows.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec validation, archive-layout, live-spec-diff, and spec-deltas.
- Changed-scope policy.
