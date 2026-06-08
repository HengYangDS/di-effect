# Proposal: DocOS Artifact Sync

---

## Why

Protected branch pre-push passed changed tests but failed full policy because generated DocOS
artifacts were stale:

- `docs/_meta/catalog.json`
- `docs/_meta/fact_ledger.json`

The drift is a generated size projection after the quality tooling inventory changed. The registry
truth is unchanged; the generated DocOS projections need to be refreshed before remote publication.

## What Changes

- Run `di-effect docs artifacts control`.
- Commit the generated catalog and fact-ledger size updates.
- Archive the repair against the existing document-lifecycle DocOS artifact synchronization
  contract.

## Non-Goals

- No manual edits to generated JSON artifacts.
- No registry semantics changes.
- No changes to DocOS artifact schema.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-artifact-publication-sync; reuse=extend; change=protected
  branch publication requires DocOS generated catalog and fact-ledger projections to match
  `di-effect docs artifacts control`; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local

## Impact

- `docs/_meta/catalog.json`
- `docs/_meta/fact_ledger.json`
