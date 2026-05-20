# Proposal: Classify Meta-Skill Opportunities

---

## Why

The skill evidence miner can now find ordinary new-skill candidates and activation coverage gaps. It
still treats second-order evidence as ordinary skill evidence. That loses an important boundary:
meta skills operate on the skill system itself, so they can affect selection, composition,
evaluation, lifecycle, and safety across the whole portfolio.

This change adds a distinct meta-skill evidence category so the opportunity pipeline can surface
second-order signals without turning every abstract concern into a broad catch-all skill.

---

## What Changes

In scope:

- Detect explicit `meta skill: <name>` evidence markers.
- Detect bounded second-order signal families: `compose`, `evaluate`, `lifecycle`, `represent`, and
  `safety`.
- Emit `meta_skill_evidence` rows with category `evidence_meta_skill`.
- Document the meta-skill taxonomy and closure rules in `di-effect-skill-evolution-ops`.

Out of scope:

- Automatically creating meta skills.
- Treating ordinary domain skill requests as meta-skill evidence.
- Replacing skill activation contracts, portfolio governance, or human review.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend;
  change=skill-opportunity discovery MUST classify evidence about managing other skills as a
  distinct meta-skill opportunity category with bounded second-order families;
  facet:lifecycle=runtime,validation; facet:surface=cli,skills,docs

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`][ref-1]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`][ref-2]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-3]
  - [`skills/di-effect-skill-evolution-ops/SKILL.md`][ref-4]
  - [`skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md`][ref-5]

- Interfaces, migrations, or operational risks:

  - Meta-skill rows are advisory; they do not create, split, or retire skills automatically.
  - The taxonomy intentionally stays small so meta skills remain governance mechanisms rather than
    broad abstractions.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-3]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-4]: ../../../../skills/di-effect-skill-evolution-ops/SKILL.md
[ref-5]: ../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md
