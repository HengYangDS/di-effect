# Proposal: Chronicle Skill Evidence Mining

---

## Why

The skill evolution model says the loop is:

`Tao -> Subject -> Skill Contract -> Skill Proof -> Chronicle Evidence -> Evolve`

`skill-scan` already mines retained evidence under `var/evidence/**`, hook timing JSONL, remote CI
JSONL, and skill opportunity history. It does not mine `var/system/chronicle.jsonl`, even though Tao
names Chronicle as the judged execution truth and the skill evolution reference treats Chronicle
evidence as part of the terminal loop.

That leaves a real discovery gap: if an execution row records "new skill discovery still has gaps"
or an explicit missing-skill marker in Chronicle, the scanner will not turn that fact into a bounded
opportunity row unless the same text appears in another evidence file.

---

## What Changes

In scope:

- Treat `var/system/chronicle.jsonl` as an approved skill evidence stream.
- Read only a bounded recent Chronicle row window.
- Convert only compact text-bearing Chronicle fields into scanner input.
- Preserve existing opportunity categories; generic discovery-gap prose remains
  `evidence_meta_skill`, while explicit missing-skill markers remain `evidence_new_skill`.
- Document Chronicle as a mined evidence input in the skill evolution reference.

Out of scope:

- Turning Chronicle into a general search index.
- Adding SQLite, DuckDB, or a new query registry.
- Reading full raw Chronicle rows as prompt-sized text.
- Creating a new skill.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-discovery; reuse=extend; change=mine bounded
  Chronicle rows as skill discovery evidence; facet:surface=skills,cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/chronicle.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`

- Interfaces, migrations, or operational risks:

  - No CLI option changes.
  - The scanner still emits opportunities only when Chronicle carries explicit bounded evidence.
  - Runtime `var/system/chronicle.jsonl` remains ignored local evidence; this change only reads it.
