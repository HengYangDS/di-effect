# Design: Generated Artifact Resolution

## Context

Generated docs and reports are not owner truth. The repository already treats `docs/_generated`,
DocOS catalogs, API reference output, and report surfaces as projections. The retained design-prep
worktree may contain useful historical evidence, but copying generated output from that branch would
create drift instead of resolving it.

## Decisions

1. Reject only generated/report families with existing owner-truth evidence.
1. Use scoped `path_prefix` rows for generated directories and exact `path` rows for generated
   metadata files.
1. Do not reject substantive source docs, ADR bodies, rules, skills, package code, or tests in this
   batch.
1. Keep the quarry retained for future inspection when generated output points to an underlying
   source change that still needs review.

## Validation

- `design-prep-resolutions` must report all new rows as applied and error-free.
- `design-prep-slices` must show the generated artifact entries removed from open queue counts.
- OpenSpec archive layout and active-change state must close cleanly.
