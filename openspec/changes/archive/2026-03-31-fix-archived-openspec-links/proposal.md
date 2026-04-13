# Proposal: Fix archived OpenSpec repo-relative links

______________________________________________________________________

## Why

An archive-focused documentation link audit identified 35 broken links, all from the same class of
defect: archived OpenSpec change documents under `openspec/changes/archive/2026-03-31-*` still
carry repo-root relative Markdown links from their pre-archive location. Once a change moves under
`openspec/changes/archive/<date-slug>/`, those `../../../...` targets resolve one directory too
shallow and become broken archive debt.

This is not just a one-off content cleanup problem. The current repo-local archive closeout flow
can archive a change successfully while leaving those stale relative links behind, which means new
archive debt can be generated again unless the closeout normalization logic is tightened.

The broader full-repository doc link audit still contains separate missing-target debt, but that is
out of scope for this archive-transition fix.

______________________________________________________________________

## What Changes

In scope:

- teach repo-local OpenSpec archive reference cleanup to rewrite repo-root relative Markdown links
  after a change moves into the canonical archive path
- add regression coverage for archived Markdown link normalization
- re-run canonical archive normalization to repair the current archived OpenSpec link debt in place

Out of scope:

- changing active change authoring conventions outside the archive transition path
- rewriting unrelated archive content beyond the broken repo-relative link normalization

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: change=repo-local archive closeout MUST preserve valid repo-relative links in archived OpenSpec artifacts after the archive path transition; facet:lifecycle=archive,validation; facet:surface=docs,cli; facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_archive_references.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_archive_references.py)
  - [`tests/unit/di_effect_tooling/test_openspec_archive_layout.py`](../../../../tests/unit/di_effect_tooling/test_openspec_archive_layout.py)
  - [`openspec/changes/archive/`](../)

- Interfaces, migrations, or operational risks:

  - archive normalization rewrites archived Markdown link targets in place; no runtime or delivery interface changes
