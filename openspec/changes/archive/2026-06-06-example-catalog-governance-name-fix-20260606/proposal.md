# Proposal: Example Catalog Governance Name Fix

---

## Why

Full pre-push semantic naming flagged `examples/current-state.md` because `current` is an unstable
filename token. The document is actually the catalog authority, closed issue ledger, and follow-up
plan for examples, so the stable role name is catalog governance rather than a temporal state.

## What Changes

- Rename `examples/current-state.md` to `examples/catalog-governance.md`.
- Update active and archived references to the renamed document.
- Add document-lifecycle coverage for stable role filenames on active examples governance docs.

## Non-Goals

- No content rewrite beyond the title and stale role wording.
- No examples catalog behavior change.
- No semantic naming policy redesign.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=examples-catalog-governance-filename; reuse=extend; change=active
  examples governance documents must use stable role filenames instead of temporal state labels;
  facet:lifecycle=validation,authoring; facet:surface=docs; facet:authority=repo-local
