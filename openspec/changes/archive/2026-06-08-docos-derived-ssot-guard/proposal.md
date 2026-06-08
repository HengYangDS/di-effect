# Proposal: DocOS Derived SSOT Guard

## Why

The DocOS operating model states that generated and derived views route readers to owner authority
instead of owning facts. The registry still contains three generated decision projections with
`authority = "derived"` and `source_of_truth = true`, so the machine metadata violates the SSOT
contract even though the current semantic-audit check passes.

## What Changes

- Correct generated decision projection registry rows so they are derived views, not source-of-truth
  surfaces.
- Extend the existing DocOS semantic audit to report derived/generated registry rows that claim
  source-of-truth status.
- Add focused tests and OpenSpec coverage for the guard.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-derived-view-ssot; reuse=extend; change=semantic audit rejects
  derived/generated source-of-truth claims; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local

## Impact

- Docs metadata: `docs/_meta/registry.toml`, regenerated DocOS artifacts.
- Tooling: semantic-audit report generation.
- Tests: focused semantic-audit unit coverage.
