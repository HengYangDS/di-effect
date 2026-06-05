# Design: harness-reference-anchor-validation

---

## Context

`repo_projection_refs` are evidence pointers inside the local repository. They can point to map
fields or to repository artifacts. When a projection ref includes a Markdown anchor, the anchor is
part of the evidence claim because it narrows the projection from a broad file to a specific
requirement or section.

## Decision

- Keep validation local and read-only.
- Treat refs without `/` as map-field refs.
- Treat refs with `/` as repository artifact refs.
- For artifact refs with `#anchor`:

  - require the target artifact to be Markdown,
  - derive GitHub-style heading slugs from headings in that file,
  - require the normalized anchor to exist.

## Boundary

This is not a general link checker and does not fetch remote references. It is a targeted harness
doctor check for the repo-local projection refs that bind external analogue mechanisms to local
surfaces.
