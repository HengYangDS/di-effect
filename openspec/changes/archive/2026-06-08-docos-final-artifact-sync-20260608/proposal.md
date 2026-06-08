# Proposal: docos-final-artifact-sync-20260608

## Summary

Close the DocOS restructuring batch by regenerating tracked DocOS machine artifacts after the final
task closeout so catalog and fact-ledger projections match the current documentation graph.

---

## Why

The final integration pass found `docs/_meta/catalog.json` and `docs/_meta/fact_ledger.json` out of
date after multiple local task branches replayed onto `dev`. These files are derived control-plane
artifacts, so the repair should use the existing artifact owner command rather than hand-maintaining
JSON or adding another documentation authority.

---

## What Changes

- Regenerate tracked DocOS control artifacts with `di-effect docs artifacts control`.
- Record the closeout expectation that batch-level DocOS work reruns artifact generation and the
  artifact check after local task closeouts.
- Validate the regenerated artifacts through docs, OpenSpec, and policy gates before local closeout.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-final-artifact-sync; reuse=extend; change=DocOS batch closeout
  includes regeneration and validation of tracked control-plane artifacts after local task-branch
  replay; facet:lifecycle=archive; facet:surface=docs,schema; facet:authority=repo-local

---

## Non-Goals

- Adding a new DocOS authority surface.
- Hand-editing generated JSON artifact contents.
- Moving documentation records or changing user-facing navigation.
- Replacing catalog, fact-ledger, relation-integrity, or semantic-audit owners.
