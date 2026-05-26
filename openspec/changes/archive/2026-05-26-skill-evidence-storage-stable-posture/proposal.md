# Proposal: Skill Evidence Storage Stable Posture

---

## Why

The storage audit correctly classified append-only JSONL streams, but it wrote exact byte counts and
tail-sample byte counts for known bounded runtime streams into the skill opportunity artifact.
Policy timing JSONL grows whenever policy runs, so `skill-scan --check` could fail after a
successful policy run even when the storage posture had not changed.

The first-principles boundary is that tracked reports should encode decision posture, not volatile
runtime counters. Exact counters matter for actionable projection candidates; bounded streams only
need stable size class, owner role, and query strategy.

---

## What Changes

In scope:

- Keep exact byte and tail-sample metrics for large unclassified projection candidates.
- Replace exact counters for known bounded streams with stable size classes.
- Add a focused regression proving routine appends to bounded policy timing JSONL do not change the
  audit posture.
- Update skill evolution guidance and the live agent-surface contract.

Out of scope:

- Removing JSONL as the append-only evidence primitive.
- Adding a database, projection, or faster parser dependency.
- Changing CI policy timing writers.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-storage; reuse=extend; change=storage audit
  reports stable posture for bounded append-only streams while preserving exact metrics for
  projection candidates; facet:surface=skills,cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence_storage.py`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - `skill-scan` evidence storage audit rows now expose stable `size_class` for non-actionable
    bounded streams.
  - Projection candidate rows still carry exact `bytes` and `tail_sample_bytes` for actionable owner
    follow-up.
