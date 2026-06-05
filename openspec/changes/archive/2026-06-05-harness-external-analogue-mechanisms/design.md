# Design: harness-external-analogue-mechanisms

---

## Context

External harness analogues are useful because they show recurring mechanisms: specification
lifecycle, task decomposition, skill methods, worktree isolation, protocol membranes, review, and
proof feedback loops. They are dangerous when their vocabulary becomes an unexamined local
authority.

The repository already blocks external vocabulary drift in agent authority text. The missing piece
is the positive side of the boundary: the map should say what mechanism the analogue contributes and
where the repository projects that mechanism locally.

## Decision

- Add bounded `mechanism_facets` to external reference rows.
- Add `repo_projection_refs` so every external mechanism points back to map fields or repository
  artifacts.
- Project the external-reference rows through the status report so agents can inspect the mechanism
  mapping without reading only the research dossier.

## Boundary

- External references remain evidence, not authority.
- Validation remains local and must not fetch remote references.
- Mechanism facets are intentionally coarse; they classify harness patterns without importing
  external phase names as repo semantics.
