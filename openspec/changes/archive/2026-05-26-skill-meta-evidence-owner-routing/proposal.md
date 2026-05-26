# Proposal: Skill Meta Evidence Owner Routing

---

## Why

`skill-scan` correctly classified second-order evidence such as hook timing budget overruns and
skill-discovery gaps into bounded meta-skill families like `evaluate`. However, the report placed
labels such as `candidate:meta:evaluate` in the `Skill` field. That label is useful as a subject,
but it is not an active skill owner and can make the portfolio appear to require a new skill when
the existing owner is `di-effect-skill-portfolio-governance`.

The lower-entropy fix is to keep the bounded meta taxonomy while making the owner explicit in the
row itself.

---

## What Changes

In scope:

- Route `evidence_meta_skill` opportunity rows to `di-effect-skill-portfolio-governance` in the
  `skill` field.
- Keep `meta_skill_kind` as the MECE family marker for `compose`, `evaluate`, `lifecycle`,
  `represent`, `safety`, or explicit meta names.
- Give meta evidence rows unique owner-scoped ids.
- Update tests, skill guidance, and the live agent-surface contract.

Out of scope:

- Creating a new meta skill.
- Reclassifying ordinary explicit missing-skill evidence.
- Changing the `skill-sync` owner rule for compatibility with older candidate rows.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-mining; reuse=extend; change=meta-skill evidence
  rows keep bounded `meta_skill_kind` taxonomy while naming the existing skill portfolio owner in
  the `skill` field; facet:surface=skills,cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_chronicle_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_command.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_task_projection.py`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - `skill-scan` JSON/Markdown rows for `evidence_meta_skill` now name the active portfolio owner.
  - Existing task projection remains backward compatible with older `candidate:*` rows.
