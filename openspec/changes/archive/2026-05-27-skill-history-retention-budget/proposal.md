# Proposal: Skill Opportunity History Retention Budget

---

## Why

`skill-scan` now writes timestamped opportunity snapshots so future scans can mine recent
self-evolution evidence. That loop is useful, but it was unbounded: every non-check scan added one
JSON snapshot, and the evidence scanner recursively considered the history directory again.

The Tao-aligned fix is not a new datastore or registry. Keep the existing ignored local history
surface, but make both write-side retention and read-side evidence mining bounded by a small recent
snapshot window.

## What Changes

In scope:

- Add a skill-opportunity history snapshot retention budget.
- Prune old same-stem opportunity snapshots after `skill-scan` writes a new snapshot.
- Mine only the recent opportunity snapshot window as historical skill evidence.
- Document the bounded history semantics in the skill evolution reference.

Out of scope:

- Adding SQLite, DuckDB, `orjson`, or another persistence/query layer.
- Creating a new skill for evidence storage.
- Rewriting Chronicle or remote CI evidence storage.
- Deleting unrelated runtime evidence outside same-stem opportunity history snapshots.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-history; reuse=extend; change=skill
  opportunity history is bounded on write and read so self-evolution evidence does not become an
  unbounded scanner input; facet:surface=skills

## Validation

- Focused artifact IO and skill opportunity evidence tests.
- `di-effect repo opportunity skill-scan --check`.
- `di-effect repo opportunity skill-proof --check --fail-on-findings`.
- OpenSpec strict validation and changed-scope policy.
