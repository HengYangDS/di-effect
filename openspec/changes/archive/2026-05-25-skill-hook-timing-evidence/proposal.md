# Proposal: Skill Hook Timing Evidence

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Mine existing hook timing telemetry as bounded skill-evolution evidence when a hook exceeds its
timing budget.

---

## Why

The repository already persists pre-commit and pre-push hook timing events under
`var/reports/hooks/*.events.jsonl`. Recent closeout attempts repeatedly produced pre-push timing
budget warnings. Those warnings are execution facts, but `skill-scan` did not read that chronicle
surface, so feedback-loop latency stayed in terminal output instead of entering the skill evolution
loop.

The first-principles fix is to reuse the existing timing chronicle and map only explicit
`budget_exceeded=true` rows into the bounded `evaluate` meta-skill family. That keeps discovery
mechanical and prevents ordinary successful timing telemetry from becoming noise.

---

## What Changes

- Include `var/reports/hooks/pre-commit.events.jsonl` and `var/reports/hooks/pre-push.events.jsonl`
  as bounded evidence inputs.
- Classify hook timing budget overruns as `candidate:meta:evaluate`.
- Ignore hook timing events without a budget overrun.
- Keep generated policy artifacts excluded from skill evidence mining.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=hook timing
  budget-overrun telemetry is mined as bounded evaluate meta-skill evidence; facet:surface=skills

---

## Non-Goals

- No new skill.
- No new evidence taxonomy.
- No new hook telemetry writer.
- No inference from ordinary successful hook timing rows.
