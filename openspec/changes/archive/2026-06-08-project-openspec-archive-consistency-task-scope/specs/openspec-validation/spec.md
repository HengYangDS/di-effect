# Delta: OpenSpec Archive Consistency Task Scope

---

## MODIFIED Requirements

### Requirement: Live Spec Diff Guards Scenario Retention

Repo-local OpenSpec validation MUST scope changed archived delta semantic consistency to task
worktree closeout rather than primary checkout archive-history scans.

#### Scenario: archive delta semantic consistency is task-scoped

- GIVEN `di-effect repo openspec check live-spec-diff` evaluates changed archived delta specs
- WHEN the command runs from a linked `task/*` worktree
- THEN it MUST check archived delta requirement semantics against matching live requirement headings
- AND when the command runs from a non-task branch such as primary `dev`
- THEN it MUST continue using archived delta specs as scope evidence without scanning their
  requirement semantics as the current task surface
