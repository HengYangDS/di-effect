# Proposal: Skill Evidence Parser Activation

---

## Why

Skill opportunity discovery now uses dedicated structured evidence parsers under
`repo/opportunity/evidence/`, but those parser files currently activate only the generic code-change
skill. That leaves the skill self-discovery mechanism partially outside the skill-portfolio owner
that governs scanner semantics, taxonomy, and proof behavior.

This is a small SSOT coverage correction: the code remains package implementation, but the semantic
owner for skill evidence parser behavior must be the skill portfolio contract.

---

## What Changes

In scope:

- Add the skill evidence parser package path to the `di-effect-skill-portfolio-governance`
  activation contract.
- Add proof coverage that treats skill evidence parser changes as skill-portfolio primary work with
  code-change implementation as support.
- Validate activation, scanner, proof, and changed-scope governance gates.

Out of scope:

- Creating a new skill or meta-skill.
- Changing evidence parsing behavior for hook timing, remote CI, or generic text evidence.
- Changing policy or pre-push timing budgets.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-portfolio-evidence-parsers; reuse=extend; change=skill
  evidence parser implementation paths activate the skill-portfolio owner before generic code-change
  support; facet:surface=skills

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_activation_contracts.toml`
  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Activation output for
    `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/**` will include
    `di-effect-skill-portfolio-governance` as the primary semantic owner.
