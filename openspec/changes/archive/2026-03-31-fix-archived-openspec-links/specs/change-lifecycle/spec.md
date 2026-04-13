# Delta for Change Lifecycle

______________________________________________________________________

## ADDED Requirements

### Requirement: Archive Closeout Preserves Archived Markdown Link Validity

Repo-local OpenSpec archive closeout MUST preserve valid repo-relative Markdown links after an
active change moves into the canonical archive path.

#### Scenario: archived change rewrites repo-root relative links after path transition

- GIVEN an active change document contains Markdown links that correctly target repo-root surfaces
  from `openspec/changes/<slug>/`
- WHEN repo-local archive closeout moves that change under `openspec/changes/archive/<date-slug>/`
- THEN the archived Markdown MUST rewrite those repo-root relative link targets so they still
  resolve from the archived path
- AND change-local links that remain valid inside the archived change directory MUST stay unchanged
- AND archive closeout MUST NOT succeed while leaving those moved repo-root relative links broken
