# Proposal: docos-registry-row-type-stability-20260606

## Summary

Keep DocOS registry row construction stable when preserved relation metadata is merged into emitted
document rows.

---

## Problem

Registry sync preserves optional relation metadata from existing rows, but the emitted row must keep
one coherent mapping shape for base document fields and preserved relation fields. Without an
explicit row mapping type, static validation can reject the merge even though runtime behavior is
correct.

---

## Scope

- Make registry row construction explicitly use the common document row mapping shape.
- Keep relation metadata merged into the same emitted row as base document fields.
- Cover the behavior through the existing registry-sync focused tests.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-registry-row-type-stability-20260606; reuse=extend;
  change=DocOS registry sync relation metadata merges into emitted document rows without breaking
  static validation of row mappings; facet:lifecycle=implementation,validation; facet:surface=docs;
  facet:authority=repo-local; facet:support_status=current-lts.

---

## Non-Goals

- Changing registry schema fields.
- Changing relation metadata semantics.
