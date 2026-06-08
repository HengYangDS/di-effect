# Proposal: docos-registry-id-repair-20260608

## Summary

Repair the OPS registry ID collision introduced by concurrent operations blueprint additions.

---

## Why

`DOC-OPS-052` now belongs to `operations/blueprint/bp-039-package-topology-core-convergence.md`. The
migrated closeout and continuity documents must keep stable, unique DocOS IDs so registry validation
remains SSOT and MECE.

---

## What Changes

- Reassign the four migrated closeout/continuity operation documents from `DOC-OPS-052..055` to
  `DOC-OPS-057..060`.
- Regenerate DocOS catalog and fact ledger projections.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-registry-id-repair; reuse=extend; change=DocOS registry
  identity remains unique after concurrent operations document additions;
  facet:lifecycle=validation; facet:surface=docs,schema; facet:authority=repo-local

---

## Non-Goals

- Renaming document paths.
- Changing document authority metadata.
- Reordering existing blueprint IDs.
