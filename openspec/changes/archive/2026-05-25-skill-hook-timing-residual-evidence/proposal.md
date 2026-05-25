# Proposal: Skill Hook Timing Residual Evidence

---

## Status

- State: active
- Owner: agent-surface-contracts
- Created: 2026-05-25

---

## Summary

Make skill opportunity discovery treat hook timing budget evidence as a current residual signal
instead of a permanent historical opportunity.

---

## Why

`skill-scan` currently reports `candidate:meta:evaluate` when an approved hook timing JSONL file
contains any historical `budget_exceeded=true` row. That preserves real Chronicle facts, but it also
means an old pre-push slowdown keeps surfacing as a new skill-discovery opportunity after later hook
runs complete inside budget.

For skill discovery, this is the wrong pressure: it turns closed feedback-loop latency into a
standing meta-skill candidate and risks over-growing the portfolio.

---

## What Changes

- For approved hook timing files, mine only the latest parseable top-level hook timing row.
- Emit `candidate:meta:evaluate` only when that latest row still has `budget_exceeded=true`.
- Keep ordinary text evidence, explicit missing-skill markers, and bounded meta-skill phrases
  unchanged.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-evidence; reuse=extend; change=hook timing
  budget evidence reports current residual overruns instead of stale closed history;
  facet:surface=skills

---

## Non-Goals

- No new skill.
- No new evidence registry or parallel routing authority.
- No change to hook telemetry retention.
- No change to explicit missing-skill or prose meta-skill evidence mining.
