# Proposal: Skill Scan Evidence Storage Order

---

## Why

`skill-scan --check` can report artifact drift after routine remote CI evidence appends even when no
new skill opportunity exists. The current evidence storage audit sorts rows by exact file size
before path. Exact byte counts are intentionally hidden for known bounded streams, but they still
affect ordering, so two `<1MB` bounded streams can swap rows as append-only evidence grows.

This is a determinism gap in the scanner, not a new skill or storage backend requirement.

---

## What Changes

In scope:

- Sort evidence storage audit rows by stable decision size class, status, and path.
- Keep exact byte ordering out of known bounded stream posture.
- Preserve exact file and tail-sample sizes only for projection candidate follow-up.
- Add a focused regression test for bounded stream order under routine appends.

Out of scope:

- Changing evidence storage format.
- Adding a new index or projection.
- Reclassifying existing JSONL streams.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-evidence-storage; reuse=extend; change=known
  bounded stream rows use deterministic report ordering independent of routine exact byte-count
  changes

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence_storage.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Public command interfaces stay unchanged.
  - Existing generated artifacts may need regeneration once with the stable order.
