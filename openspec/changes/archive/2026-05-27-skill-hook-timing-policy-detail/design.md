# Design: Skill Hook Timing Policy Detail

---

## Decision

Extend the existing hook timing evidence parser instead of creating a new evidence stream owner. The
hook timing row remains the live residual trigger; matching policy timing data is supporting context
only.

## Reuse

- Reuse `var/reports/hooks/*.events.jsonl` as the hook residual source.
- Reuse `var/reports/quality/policy-step-timings.jsonl` as the policy performance source.
- Reuse bounded JSONL readers already used by skill evidence mining.
- Reuse `di-effect-skill-portfolio-governance` as the owning skill for `evaluate` meta-skill
  evidence.

## Matching Rule

When the latest parseable hook timing row is over budget and includes `stage_seconds.policy_full`,
the scanner may append policy timing detail from the latest bounded policy timing rows only when a
full-policy timing row has wall time close to that hook `policy_full` duration. The context is
compact: wall time, cache mix, executed count, and the top slowest executed steps.

If no matching policy timing row exists, the scanner keeps the existing hook budget detail. Stale or
unmatched policy timing data must not be attached.

## Non-Goals

- Do not change policy execution.
- Do not reinterpret timing budgets.
- Do not add a parallel performance-opportunity registry.
- Do not turn generated policy logs into generic skill evidence inputs.
