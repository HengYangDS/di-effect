# Proposal: Skill Discovery Evidence Signals

---

## Why

Skill discovery must turn retained execution evidence into bounded portfolio opportunities. The
current evidence miner recognizes explicit unknown skill names and several meta-skill concerns, but
it misses generic second-order signals such as "new skill discovery has gaps" or "self-discovery is
weak" when no candidate skill name is provided.

This is a discovery-loop weakness rather than a request to create another skill. Under the terminal
skill-system model, the smallest owner is the existing `evaluate` meta-skill family: the system is
being asked to measure whether the portfolio can discover missing skill opportunities.

---

## What Changes

In scope:

- Classify bounded English and Chinese skill-discovery/self-discovery gap signals as
  `evidence_meta_skill` rows under the existing `evaluate` family.
- Exclude generated policy governance facts, manifests, and policy logs from evidence mining so the
  scanner does not amplify its own validation artifacts.
- Add a focused regression test for Chinese/English discovery-gap evidence with no explicit skill
  name.
- Add an `agent-surface-contracts` scenario for discovery-gap evidence classification.

Out of scope:

- No new skill, meta-skill family, proof ledger, or routing registry.
- No change to unknown `$skill` candidate behavior.
- No broad natural-language extraction for arbitrary "need a skill" phrasing.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-discovery-evidence-signals; reuse=extend; change=skill
  opportunity evidence mining classifies bounded skill-discovery and self-discovery gap signals as
  evaluate meta-skill evidence; facet:surface=skills

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing clean scans should remain clean because the new terms are narrow and evidence-only.
  - The scanner still requires explicit unknown skill names for ordinary new-skill candidate rows.
