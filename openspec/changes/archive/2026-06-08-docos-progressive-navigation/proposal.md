# Proposal: docos-progressive-navigation-20260608

## Summary

Make DocOS navigation progressive and explicitly derived: readers start from role or task, expand to
the owning authority chain, and only then enter full indexes or generated catalogs.

---

## Why

The docs entrypoints already contain the right materials, but they mix authority, reader routing,
zone inventory, and build instructions in long pages. That increases cognitive load and makes
navigation views look more authoritative than the registry, Tao, OpenSpec, ADR/DEC, operations, or
guide owners they point to.

---

## What Changes

- Update the docs root entry and Sphinx index around role/task progressive paths.
- Refresh portal and zone pages so they route to existing registered surfaces and describe planning
  as historical evidence.
- Update collections metadata to include the moved operations and reference surfaces.
- Mark portal and zone navigation records as derived registry views rather than source authority.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-progressive-navigation; reuse=extend; change=navigation pages
  must be derived reader views that progressively disclose role, task, authority, and deep index
  paths without becoming duplicate authority; facet:lifecycle=authoring; facet:surface=docs,schema;
  facet:authority=repo-local

---

## Non-Goals

- Adding a new documentation platform.
- Replacing Sphinx, registry, or collections.
- Rewriting every downstream guide.
