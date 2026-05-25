# Proposal: Skill Evidence Marker Normalization

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Recognize subject-first explicit skill-gap markers as the same bounded evidence as existing
`missing skill: <name>` markers.

---

## Why

The scanner already mines explicit missing-skill evidence and normalizes candidate names. That keeps
new-skill discovery grounded in concrete execution evidence instead of chat memory.

However, retained execution notes often state the same fact with the subject first:

- `skill gap: release-orchestration`
- `skill needed: release-orchestration`
- `技能缺口：release-orchestration`

Before this change, those explicit markers were ignored. That weakens self-discovery because a human
can leave a concrete named candidate in evidence and still get no opportunity row.

---

## What Changes

- Treat bounded subject-first English markers such as `skill gap: <name>` and `skill needed: <name>`
  as explicit skill evidence.
- Treat bounded subject-first Chinese markers such as `技能缺口：<name>` as explicit skill evidence.
- Reuse the existing candidate-name normalization and namespace rules after extraction.
- Keep generic discovery-gap prose mapped to `candidate:meta:evaluate` unless it names an explicit
  skill candidate.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=subject-first
  explicit skill-gap markers are mined as bounded new-skill evidence before canonical name
  normalization; facet:surface=skills

---

## Non-Goals

- No new skill.
- No new evidence taxonomy.
- No fuzzy natural-language skill inference.
- No change to activation-contract ownership or proof ledger authority.
