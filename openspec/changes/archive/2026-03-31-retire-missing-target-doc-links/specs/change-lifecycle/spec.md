# Delta for Change Lifecycle

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Archive Closeout Preserves Archived Markdown Link Validity

Repo-local OpenSpec archive closeout MUST preserve valid repo-relative Markdown links after an
active change moves into the canonical archive path, and change artifacts MUST avoid dead Markdown
links for non-tracked local or runtime paths.

#### Scenario: change artifacts render non-tracked local and runtime paths as literals

- GIVEN an active or archived change artifact mentions a local-only `.ai/...` path or a runtime
  artifact path under `var/`
- AND the repository does not track a live target at that location
- WHEN maintainers clean up documentation debt in that artifact
- THEN the path MUST be rendered as a literal code reference instead of a Markdown link
- AND tracked repository targets MUST keep valid repo-relative Markdown links

#### Scenario: nested change specs keep tracked repo-root links valid

- GIVEN an active change spec under `openspec/changes/<slug>/specs/<capability>/spec.md`
- WHEN that spec links to a tracked repo-root file
- THEN the relative path MUST resolve from the nested spec location during doc-link validation
