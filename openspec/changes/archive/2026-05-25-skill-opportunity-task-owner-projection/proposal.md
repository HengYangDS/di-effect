# Proposal: Skill Opportunity Task Owner Projection

---

## Status

- State: active
- Owner: skill-portfolio-governance
- Created: 2026-05-25

---

## Summary

Project skill opportunity rows into task rows with explicit owner skill, retained source context,
and conservative recommended actions.

---

## Why

`skill-scan` can now mine concrete runtime evidence such as hook timing overruns into
`candidate:meta:evaluate`. That proves discovery, but the next step in the loop was still too weak:
`skill-sync` projected a generic task titled `candidate:meta:evaluate: meta_skill_evidence`.

That title does not name the governed owner or the decision boundary. For meta-skill and new-skill
evidence, the owner is not the candidate string. The owner is the existing skill-portfolio
governance surface, which must decide whether to update scanner/proof/contract mechanics, update an
existing skill, or only then create a new skill after repeated evidence.

---

## What Changes

- Add owner-skill projection to skill opportunity task rows.
- Route evidence-backed meta/new-skill/contract-gap opportunities to
  `di-effect-skill-portfolio-governance`.
- Preserve `sources` and `meta_skill_kind` when the source opportunity contains them.
- Add conservative `recommended_action` text so local tasks do not imply automatic skill creation.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-task-projection; reuse=extend;
  change=skill-sync task rows preserve evidence owner and action boundaries; facet:surface=skills

---

## Non-Goals

- No new skill.
- No new task provider.
- No duplicate activation-contract classification inside `skill-sync`.
- No automatic creation, splitting, or retirement of skills from a single opportunity row.
