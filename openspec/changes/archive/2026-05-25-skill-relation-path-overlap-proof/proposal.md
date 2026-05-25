# Proposal: Skill Relation Path Overlap Proof

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Make skill relation proof priority account for activation path overlap so same-file coactivation
pairs require explicit primary/supporting proof before closeout.

---

## Why

`skill-proof` can already recommend relation proof for high-risk skill pairs when both sides have
governance, validation, and coordination pressure. It does not yet account for the most concrete
coactivation signal: two declared `may_coactivate` skills can match the same changed paths.

That leaves path-overlap relations visible only as optional uncovered rows. The portfolio can be
clean while a same-file activation pair lacks a proof that decides primary and supporting skill
roles.

## What Changes

- Treat overlapping activation `path_globs` as a relation proof recommendation reason.
- Recommend a proof for uncovered `may_coactivate` relations when their activation paths overlap.
- Add focused relation proof cases for existing path-overlap skill pairs.
- Document the relation priority rule in the skill evolution reference and live agent-surface spec.

## Impact

- No new skills.
- No new registry.
- Activation contract remains the relation SSOT.
- `skill-proof` becomes stricter about concrete path-overlap relations while staying read-only.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-relation-proof; reuse=extend; change=relation proof
  priority accounts for overlapping activation path globs; reason=same-file coactivation needs
  explicit primary/supporting proof; primary invariant=activation contract remains relation SSOT;
  facet:surface=skills
