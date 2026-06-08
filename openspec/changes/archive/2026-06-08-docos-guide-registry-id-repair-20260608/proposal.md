# Proposal: docos-guide-registry-id-repair-20260608

## Summary

Repair the GUIDE registry ID collision introduced by concurrent guide authority additions.

---

## Why

`DOC-GUIDE-040` now identifies both the experiment lane runbook and the modern tooling replacement
matrix. The DocOS registry is the source of truth for document identity, so guide records must stay
unique before broader documentation organization work continues.

---

## What Changes

- Reassign `guides/reference/modern-tooling-replacement-matrix.md` from `DOC-GUIDE-040` to
  `DOC-GUIDE-041`.
- Regenerate DocOS catalog and fact ledger projections from the registry authority.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-guide-registry-id-repair; reuse=extend; change=DocOS registry
  identity remains unique after concurrent guide document additions; facet:lifecycle=validation;
  facet:surface=docs,schema; facet:authority=repo-local

---

## Non-Goals

- Renaming document paths.
- Changing guide authority metadata.
- Adding redirect or forwarding documentation surfaces.
