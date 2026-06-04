# Proposal: Pre-Push DocOS Catalog Sync

---

## Why

Protected branch publication failed because `docs/_meta/catalog.json` no longer matched the tracked
documentation corpus after local docs changes added a blueprint page. The catalog is a generated
DocOS projection and must be synchronized before remote branch publication.

## What Changes

- Regenerate the DocOS registry/catalog artifacts so `docs/_meta/catalog.json` includes the new
  blueprint document and updated size metadata.
- Regenerate the tracked all-docs toctree after archiving this change so OpenSpec archive documents
  are included in `docs/_generated/all_docs.rst`.
- Record the publication-gate regression shape in the document lifecycle spec.

## Non-Goals

- No changes to blueprint content.
- No new documentation registry authority.
- No change to DocOS artifact generation policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=prepush-docos-catalog-sync; reuse=extend; change=full policy
  requires tracked DocOS catalog projections to stay synchronized with the current docs corpus
  before protected branch publication.
