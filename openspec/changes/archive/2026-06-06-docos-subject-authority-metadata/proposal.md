# Proposal: docos-subject-authority-metadata-20260606

## Summary

Make the DocOS subject-authority graph executable by preserving optional relation metadata through
registry synchronization and generated discovery artifacts.

---

## Why

The DocOS design now treats documentation as a subject-authority graph: one registry row owns the
document identity and optional relation fields explain subject, canonical scope, derivation,
supersession, and evidence. The implementation still treated those fields as disposable unknown
keys, so a registry sync could erase authored relation metadata and generated artifacts could not
surface the graph for humans or agents.

---

## What Changes

- Preserve non-empty subject-authority relation fields during DocOS registry sync.
- Render optional relation lists as TOML arrays while omitting absent or empty relation fields.
- Project registry-owned relation fields into generated catalog and machine-doc manifest entries.
- Seed a conservative DocOS pilot across the design blueprint, operating model, and portal view.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-subject-authority-metadata; reuse=extend; change=DocOS
  registry synchronization, registry TOML rendering, and generated discovery artifacts preserve and
  project optional subject-authority relation metadata without making generated artifacts a second
  authority; facet:lifecycle=implementation,validation; facet:surface=docs,schema;
  facet:authority=repo-local

---

## Non-Goals

- Creating a separate relation index or graph database.
- Reclassifying every existing registry row.
- Changing document lifecycle status semantics.
