# Design

## Context

The docs home's first level holds `architecture`, `decisions`, `guides`, `operations` and
`research`, plus `README.md`. Three of DR-0042's seven homes have no page yet (`governance`,
`reference`, `plans`); `operations` is a name the record does not admit. No accepted spec names the
release pages' path, no test reads them, and DR-0042 states that no gate reads the role homes yet.

## Goals / Non-Goals

**Goals:**

- The docs home's first level contains only role homes and its index.
- Every link to the release pages keeps working, and the pages' history follows the move.

**Non-Goals:**

- Rewriting the moved pages' content, or filling the `governance` and `plans` homes.
- Touching archived Changes that mention the old path.

## Decisions

- **The home is `reference`.** The hub states what holds for every release and how a release is
  built; the notes record what a version changed. Both answer reference questions. `guides` would
  fit a how-to page, but the hub's facts are statements about the release train rather than steps a
  reader follows; `decisions` and `research` carry accepted reasoning and studies, not release
  history. Keeping `operations` was rejected because it is the name being removed.
- **The subject keeps its name below the home.** `reference/release/` keeps the `release` subject and
  the file names, so relative links inside the pages and external references differ only in the home
  segment.
- **Front-matter subjects follow the home.** A subject names the page's place; `di-effect:operations:…`
  would point at a directory that no longer exists.

## Risks / Trade-offs

- **External links to the old path break.** The path is public (package READMEs, `CHANGELOG.md`).
  The repository's link check runs in the change's checks and in the proof; a static tree cannot
  redirect, so the repair is the links the repository itself holds.
- **A later role check may place `history` pages elsewhere.** DR-0042 defers the role-to-home table
  to a check after 0.2.0; if it puts `history` outside `reference`, these notes move once more.
