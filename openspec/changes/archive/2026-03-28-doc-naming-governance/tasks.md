# Tasks: Doc Naming Governance

## Status

- State: archived
- Progress: 13/13 completed
- Last Updated: 2026-03-28

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope stays limited to naming exception governance, live inventory checks,
  and shared allowlists.
- [x] 0.2 Route the behavior changes to `document-lifecycle` and add a matching delta spec.
- [x] 0.3 Record the design decisions for review-window gating and repo-root convention handling.

______________________________________________________________________

## Implementation

- [x] 1.1 Add `governance.review_window_days` and load-time validation for doc naming exceptions.
- [x] 1.2 Normalize repo-root convention filenames separately so `LICENSE`-style basenames remain
  valid without widening docs filename rules.
- [x] 1.3 Fail the docs naming lane when convention, ordered-dir, or exempt-dir inventories no
  longer resolve to live governed surfaces.
- [x] 1.4 Fail the repo-wide casing lane when repo convention files or root-allowed Markdown paths
  drift away from the live repository surface.
- [x] 1.5 Refresh policy defaults and regression tests to cover stale-inventory and review-window
  failures.
- [x] 1.6 Teach DocOS registry synchronization to preserve existing `doc_id` values through tracked
  redirect-backed path renames.
- [x] 1.7 Rename ADR/DEC active decision roots from `current/` to `accepted/` and refresh active
  repo consumers to the new canonical paths.
- [x] 1.8 Publish compatibility redirects and retire the temporary ADR/DEC naming exceptions in the
  same change.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit and static validation for doc naming policy and gate behavior.
- [x] 2.2 Re-run redirect, registry, naming, link, stable-path, and OpenSpec validation after the
  ADR/DEC collection migration.
