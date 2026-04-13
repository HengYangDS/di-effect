# Design: Fix archived OpenSpec repo-relative links

______________________________________________________________________

## Context

Archived change documents inherit their Markdown body from the active change directory. The move to
`openspec/changes/archive/<date-slug>/` adds one extra path segment between the document and the
repository root, so any repo-root relative target that was correct as `../../../...` while the
change was active becomes invalid after archive.

The current cleanup layer already rewrites some archive-local references, but it does not normalize
that generic repo-root relative case. As a result, archive closeout can succeed while silently
leaving broken links behind.

______________________________________________________________________

## Decisions

1. Normalize archived Markdown links during archive cleanup instead of hand-editing each archive.

   - This fixes future archives at the point where the path transition happens.
   - It also gives the existing normalization command a reusable rule for current archive debt.

1. Restrict the rewrite to archived Markdown link targets that clearly point back to repo-root
   surfaces.

   - Change-local links such as `specs/...` must remain untouched.
   - Repo-root relative links that begin with `../../../` in archived change docs gain exactly one
     extra `../`.

1. Decide whether to rewrite by validating the archived target on disk.

   - If the current `../../../...` target still resolves inside the repository, leave it unchanged.
   - Rewrite only when the current archived target is missing and the one-level-deeper
     `../../../../...` target resolves inside the repository.
   - This avoids corrupting valid `openspec/`-local references such as `../../../specs` or
     `../../../config.yaml` while still fixing moved repo-root links.

______________________________________________________________________

## Consequences

- Positive:

  - full doc link audits stop failing on archive-transition residue
  - future `archive_openspec_change` runs no longer reintroduce this link debt

- Negative:

  - archived Markdown text changes in place once the normalization rule is applied
