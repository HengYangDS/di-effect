# Proposal: Hook Timing Skill Evidence Detail

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Preserve hook timing budget-overrun details in skill opportunity evidence and projected skill tasks.

---

## Why

Hook timing telemetry already tells the scanner when a skill-evolution signal exists, but the
current opportunity row only says `candidate:meta:evaluate` and points at the JSONL file. That is
too lossy: the actionable fact is whether the residual is `policy_full`, `serial_steps`, `total`, or
another stage.

The smaller fix is to keep using the existing `evaluate` meta-skill family while carrying the latest
structured `budget_violations` detail into the opportunity row and skill task projection.

---

## What Changes

- Extract budget violation detail from the latest parseable over-budget hook timing event.
- Add source-level detail to evidence-backed meta-skill opportunity rows when available.
- Preserve source-level detail in `skill-sync` task projection.
- Keep the existing skill taxonomy and owner routing unchanged.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=hook timing
  budget-overrun details remain attached to evaluate meta-skill evidence; facet:surface=skills

---

## Non-Goals

- No new skill.
- No new evidence root.
- No new performance budget.
- No GitLab API polling in `skill-scan`.
