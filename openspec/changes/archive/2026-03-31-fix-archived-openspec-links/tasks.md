# Tasks: Fix archived OpenSpec repo-relative links

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the archive-transition residue is a distinct broken-link class and isolate the
  remaining missing-target debt for follow-up.
- [x] 0.2 Route the archive-transition behavior through `change-lifecycle` and add a matching delta
  spec.
- [x] 0.3 Keep the scope limited to archive normalization rather than widening into a full docs
  rewrite.

______________________________________________________________________

## Implementation

- [x] 1.1 Update archive reference normalization so archived Markdown rewrites repo-root relative
  links after the change directory moves under `openspec/changes/archive/`.
- [x] 1.2 Add regression coverage for the new archived link rewrite behavior.
- [x] 1.3 Re-run canonical archive normalization to repair the current archived Markdown files in
  place.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted archive-layout and archive-closeout tests for the updated normalization
  behavior.
- [x] 2.2 Re-run the full documentation link audit and `openspec validate --changes`, confirming
  the archive-residue failures are removed while unrelated missing-target debt remains out of scope.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after merge.
