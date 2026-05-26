# Proposal: Skill Storage Decision Size Class

---

## Why

The evidence storage audit stopped writing exact byte counts for bounded streams, but its small
size-class buckets still let routine policy timing appends cross `<10KB` / `>=10KB` boundaries. For
known bounded streams, those prompt-size buckets do not change the storage decision: the relevant
posture is whether the stream is known bounded, large, or a projection candidate.

The lower-entropy fix is to keep size classes at decision thresholds instead of small runtime
counter thresholds.

---

## What Changes

In scope:

- Use `<1MB`, `>=1MB`, and `>=10MB` size classes for evidence storage audit posture.
- Keep exact byte and tail-sample metrics scoped to unclassified projection candidates.
- Preserve the existing JSONL storage policy and bounded stream strategies.

Out of scope:

- Adding a new datastore or parser dependency.
- Removing hook or policy timing JSONL streams.
- Changing the skill evidence owner routing behavior.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-evidence-storage; reuse=extend; change=bounded stream
  size classes use decision thresholds so routine small appends do not create artifact drift;
  facet:surface=skills,cli

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - `skill-scan` storage audit remains schema-compatible but reports coarser non-actionable size
    classes for bounded streams.
