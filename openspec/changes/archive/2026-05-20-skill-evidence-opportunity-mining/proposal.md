# Proposal: Mine Skill Opportunity Evidence

---

## Why

The skill portfolio now has strong structural checks for references, frontmatter, and interface
alignment, but the opportunity scanner still treated runtime friction as an external review task.
That left new-skill discovery dependent on chat memory or manual notes rather than retained
evidence.

This change makes concrete execution evidence part of the same local skill-opportunity artifact
flow. The scanner can now surface unknown `$skill` intent and repeated uncovered path evidence while
keeping activation contracts as the coverage SSOT.

---

## What Changes

In scope:

- Extend `di-effect repo opportunity skill-scan` so it appends evidence-backed opportunity rows
  after structural portfolio scanning.
- Add a dedicated evidence-mining module that reads bounded local evidence inputs and classifies
  rows as `evidence_new_skill` or `evidence_contract_gap`.
- Preserve `.config/tooling/repo/skill_activation_contracts.toml` as the coverage authority for path
  matching.
- Document the evidence-mining semantics in `di-effect-skill-evolution-ops`.

Out of scope:

- Automatically creating or retiring skills from evidence rows.
- Ingesting live `var/artifacts/skills/opportunities.*` output back into the same scan.
- Replacing human review of candidate skills, trigger examples, or validation prompts.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend;
  change=skill-opportunity discovery MUST mine bounded retained evidence for unknown skill intent
  and repeated activation coverage gaps while preserving the tracked activation contract as coverage
  authority; facet:lifecycle=runtime,validation; facet:surface=cli,skills,docs

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`][ref-1]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py`][ref-2]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`][ref-3]
  - [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-4]
  - [`skills/di-effect-skill-evolution-ops/SKILL.md`][ref-5]
  - [`skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md`][ref-6]

- Interfaces, migrations, or operational risks:

  - Evidence rows are advisory backlog signals, not automatic mutation authority.
  - The repeated-source threshold intentionally suppresses single-source uncovered path noise.
  - Unknown `$skill` evidence can surface after one source because the signal is explicit, but a
    reviewer still decides whether to create or update a skill.

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_scan.py
[ref-3]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-4]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-5]: ../../../../skills/di-effect-skill-evolution-ops/SKILL.md
[ref-6]: ../../../../skills/di-effect-skill-evolution-ops/references/skill_evolution_reference.md
