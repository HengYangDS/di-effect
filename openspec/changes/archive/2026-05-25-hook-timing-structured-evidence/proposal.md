# Proposal: Hook Timing Structured Evidence

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Parse hook timing JSONL as structured chronicle evidence instead of matching `budget_exceeded`
tokens in raw text.

---

## Why

Hook timing telemetry is retained execution truth. The scanner should trust the hook event schema,
not incidental text inside the JSONL file. Raw token matching can treat nested diagnostics or copied
strings as top-level budget overruns.

The smaller fix is to parse only the two approved hook timing files as JSONL and classify an
`evaluate` meta-skill signal only when a row's top-level `budget_exceeded` field is the boolean
`true`.

---

## What Changes

- Parse `var/reports/hooks/pre-commit.events.jsonl` and `var/reports/hooks/pre-push.events.jsonl` as
  JSONL evidence.
- Treat only top-level `budget_exceeded: true` as hook timing overrun evidence.
- Ignore nested or textual `budget_exceeded` tokens inside hook timing files.
- Keep ordinary prose signals such as `timing budget exceeded` and `feedback loop latency` available
  for human-written evidence notes.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=hook timing
  evidence is parsed as structured JSONL; facet:surface=skills

---

## Non-Goals

- No new telemetry writer.
- No new skill or evidence taxonomy.
- No broad JSON schema validator for all retained evidence.
- No event-count scoring change.
