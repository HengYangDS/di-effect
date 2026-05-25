# Proposal: Skill Evidence Name Normalization

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Normalize explicit missing-skill evidence to canonical tracked skill identities before reporting
new-skill candidates.

---

## Why

The tracked portfolio uses canonical `di-effect-*` and `openspec-*` skill names, but human evidence
often uses shorthand such as `quality-gate-triage`. Before this change, the scanner treated that
shorthand as a separate unknown skill even when `di-effect-quality-gate-triage` already existed.

That creates two discovery problems:

- Existing skills can be reported as false new-skill candidates.
- Bare unknown candidates can drift toward noncanonical skill names instead of the repository's
  tracked skill families.

---

## What Changes

- Normalize bare explicit skill markers to an existing namespaced skill when one matches.
- Normalize bare unknown repo-skill candidates to the repository default `di-effect-*` namespace
  when the active portfolio is fully namespaced.
- Keep namespaced `$di-effect-*` and `$openspec-*` tokens unchanged.
- Keep portfolios with bare active skill names unchanged so tests and non-repo consumers do not
  inherit a forced namespace.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=explicit
  skill evidence names normalize to canonical tracked skill namespaces before new-skill rows are
  emitted; facet:surface=skills

---

## Non-Goals

- No new skill.
- No new evidence taxonomy.
- No fuzzy natural-language skill naming.
- No change to activation-contract ownership rules.
