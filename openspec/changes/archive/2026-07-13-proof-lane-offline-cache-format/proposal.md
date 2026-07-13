# Proposal: Normalize Offline Pre-Commit Cache Requirement Layout

---

## Why

The canonical Markdown formatter places executable requirements before reference definitions. When
the hook-runtime change made `proof-lane-execution` part of the changed scope, the formatter exposed
an older `Offline Pre-Commit Cache Admission` requirement that sat after its reference block. The
normalization is behavior-preserving, but the live-spec-diff guard correctly requires explicit
OpenSpec coverage for the moved requirement.

---

## What Changes

In scope:

- Retain the offline cache admission requirement and both scenarios under canonical requirement
  ordering before reference definitions.
- Record the structural normalization through the existing `proof-lane-execution` capability.

Out of scope:

- Changing offline pipeline semantics, cache admission criteria, or CI commands.
- Adding a new capability, formatter, or validation workflow.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=offline-precommit-cache-requirement-layout; reuse=extend;
  change=the existing offline cache admission requirement is retained under canonical Markdown
  requirement ordering; facet:lifecycle=validation; facet:surface=schema; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - This is a no-semantic-change normalization. The full requirement and both scenarios remain
    unchanged; rollback is a reversible document ordering change.
