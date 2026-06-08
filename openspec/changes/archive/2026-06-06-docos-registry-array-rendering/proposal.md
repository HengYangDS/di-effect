# Proposal: docos-registry-array-rendering-20260606

## Summary

Make DocOS registry TOML rendering stable with the repository TOML formatter for relation arrays.

---

## Problem

`di-effect docs sync registry --check` can report `docs/_meta/registry.toml` as stale when the
renderer emits a long relation array on one line, while the tracked TOML formatter expands the same
array across multiple lines. This creates a loop where registry sync and formatting disagree.

---

## Scope

- Update the DocOS registry TOML renderer to expand arrays when the assignment exceeds the tracked
  TOML column width.
- Preserve compact inline arrays for short relation fields.
- Cover the rendering contract with focused registry-sync tests.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-registry-array-rendering-20260606; reuse=extend; change=DocOS
  registry TOML relation-array rendering remains stable with the tracked TOML formatter and
  registry-sync checks; facet:lifecycle=implementation,validation; facet:surface=docs,cli;
  facet:authority=repo-local; facet:support_status=current-lts.

---

## Non-Goals

- Changing DocOS registry schema fields.
- Reclassifying existing documents.
- Replacing the TOML formatter or registry synchronization command.
