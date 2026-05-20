# Proposal: Govern Skill Eval Harnesses

---

## Why

The skill portfolio now has structural checks, evidence mining, and bounded meta-skill
classification. That still leaves a deeper gap: a skill can look well formed while its actual
activation behavior is unproven. High-impact skills, especially meta skills, need repeatable
positive, negative, boundary, and closure checks so the portfolio can evolve from evidence rather
than chat-local confidence.

---

## What Changes

In scope:

- Add `skills/<skill>/eval.yaml` as the optional skill behavior-proof contract.
- Validate present eval contracts through `di-effect repo opportunity skill-scan`.
- Require an eval contract when active skill guidance discusses meta skills, skill evaluation,
  trigger accuracy, negative controls, or forward tests.
- Seed `di-effect-skill-evolution-ops` with a first eval contract.
- Document eval harness semantics without replacing activation contracts or interface metadata.

Out of scope:

- Replacing `.config/tooling/repo/skill_activation_contracts.toml` as the activation coverage SSOT.
- Forcing every small domain skill to carry an eval harness immediately.
- Executing prompts automatically in this change.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-eval-harness; reuse=extend; change=tracked skills MAY
  publish `skills/<skill>/eval.yaml` behavior-proof contracts, and skill-opportunity discovery MUST
  validate those contracts while requiring them for meta-skill or skill-evaluation guidance;
  facet:lifecycle=runtime,validation; facet:surface=skills,cli,docs

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py`][ref-1]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`][ref-2]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-3]
  - [`skills/README.md`][ref-4]
  - [`skills/di-effect-skill-evolution-ops/SKILL.md`][ref-5]
  - [`skills/di-effect-skill-evolution-ops/eval.yaml`][ref-6]
  - [`skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md`][ref-7]

- Interfaces, migrations, or operational risks:

  - `eval.yaml` is additive and optional except for active meta-skill or skill-evaluation guidance.
  - The neutral skill interface remains the only canonical machine interface in its reserved
    subdirectory.
  - Activation coverage remains governed by `.config/tooling/repo/skill_activation_contracts.toml`.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-3]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-4]: ../../../../skills/README.md
[ref-5]: ../../../../skills/di-effect-skill-evolution-ops/SKILL.md
[ref-6]: ../../../../skills/di-effect-skill-evolution-ops/eval.yaml
[ref-7]: ../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md
