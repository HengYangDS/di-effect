# Proposal: Harden Skill Evidence Mining

---

## Why

As of 2026-05-22, skill self-evolution depends on retained execution evidence, but the scanner only
recognized English markers for unknown skills and second-order meta-skill signals. The repository's
actual operating language often includes Chinese corrections such as missing skills, wrong routing,
trigger errors, lifecycle drift, representation gaps, and safety concerns.

If those notes stay invisible to the scanner, the self-evolution loop is clean only for part of the
evidence stream. This change makes evidence mining language-tolerant while keeping the taxonomy,
activation contract, and proof ledger as the single governed truth.

---

## What Changes

In scope:

- Extend skill-opportunity evidence mining to recognize Chinese and English markers for unknown
  skills, meta-skill candidates, routing misses, trigger errors, lifecycle drift, representation
  gaps, and safety/supply-chain signals.
- Keep emitted opportunity categories and meta-skill families machine-stable.
- Update the skill portfolio contract, proof case, and reference guidance for language-tolerant
  evidence mining.
- Add focused tests for Chinese unknown-skill markers and Chinese meta-skill signals.

Out of scope:

- Creating a language-specific skill taxonomy.
- Creating a new meta skill from a single evidence note.
- Replacing activation contracts, skill proofs, or scanner output with prose-only backlog entries.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-evidence-mining; reuse=extend;
  change=skill-opportunity evidence mining must accept repository operating-language evidence while
  preserving the stable unknown-skill, contract-gap, and meta-skill opportunity taxonomy;
  facet:surface=skills,cli,schema; facet:lifecycle=activation,validation

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `.config/tooling/repo/skill_activation_contracts.toml`
  - `.config/tooling/repo/skill_proofs.yaml`
  - `skills/di-effect-skill-portfolio-governance/SKILL.md`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`

- Interfaces, migrations, or operational risks:

  - No public command changes.
  - The scanner emits the same categories as before; only recognized evidence language expands.
