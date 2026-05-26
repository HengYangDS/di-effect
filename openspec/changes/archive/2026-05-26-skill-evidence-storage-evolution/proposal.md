# Proposal: Skill Evidence Storage Evolution

---

## Why

Large JSONL evidence streams are good append-only fact carriers, but they are bad prompt documents
and poor ad-hoc query stores. The repository already uses tail-bounded JSONL helpers and keeps
Chronicle as judged execution truth, yet `skill-scan` did not expose a first-class storage/query
posture. That left an avoidable gap: agents could debate whether JSONL, Chronicle, `orjson`, SQLite,
or another projection is "best" without machine evidence showing stream size, bounded-reader status,
and projection need.

The lower-entropy fix is not a new datastore or parser API. It is a read-only audit inside the
existing skill opportunity report so storage pressure becomes evidence in the same scanner/proof
loop that owns skill self-evolution.

---

## What Changes

In scope:

- Add a read-only JSONL evidence storage audit to the skill opportunity report.
- Classify known append-only streams by bounded reader strategy instead of treating large JSONL as
  automatically wrong.
- Route large unclassified evidence JSONL streams to the existing skill portfolio owner as an
  `evidence_existing_skill` opportunity.
- Preserve the repository decision that `orjson` is optional and must enter through canonical JSON
  helpers only after profiling evidence.
- Add focused tests, skill proof coverage, and skill guidance for the storage/query boundary.

Out of scope:

- Replacing JSONL or Chronicle.
- Adding SQLite, DuckDB, `orjson`, `msgspec`, OPA/Rego, or another policy/query engine.
- Creating a new storage skill or catch-all meta skill.
- Mutating runtime `var/` artifacts as part of tracked source changes.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-storage; reuse=extend; change=skill opportunity
  reports expose JSONL storage/query posture and route unclassified large evidence streams to the
  existing skill portfolio owner; facet:surface=skills,cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence_storage.py`
  - `.config/tooling/repo/skill_proofs.toml`
  - `skills/di-effect-skill-portfolio-governance/SKILL.md`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - `skill-scan` JSON/Markdown gains an `evidence_storage` section.
  - Opportunity count remains limited to actionable rows; bounded known JSONL streams are reported
    as audit facts, not live work.
  - Large unclassified evidence JSONL can now produce a skill portfolio improvement row.
