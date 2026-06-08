# Proposal: DocOS Artifacts Post-Policy Sync

---

## Why

The strict pre-push policy detected stale DocOS control artifacts after the latest local closeouts:
`docs/_meta/catalog.json` and `docs/_meta/fact_ledger.json` no longer matched
`di-effect docs artifacts control`.

## What Changes

In scope:

- Refresh the tracked DocOS control artifacts through `di-effect docs artifacts control`.
- Record the generated-artifact repair as an OpenSpec lifecycle cycle.

Out of scope:

- Manual edits to generated JSON.
- Changes to DocOS registry semantics.
- Changes to document metadata or navigation prose.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-control-artifact-sync; reuse=extend; change=Post-policy
  generated DocOS metadata repairs must refresh tracked control artifacts through artifact control;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- `docs/_meta/catalog.json`
- `docs/_meta/fact_ledger.json`
- `openspec/specs/document-lifecycle/spec.md`
