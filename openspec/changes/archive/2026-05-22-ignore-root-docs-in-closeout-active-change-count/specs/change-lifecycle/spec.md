# Delta for change-lifecycle

---

## MODIFIED Requirements

### Requirement: Task Closeout Active Change Review Is Branch Scoped

Task closeout audit MUST base active OpenSpec change review on active change directories changed by
the task branch, not on every active change directory present in the worktree.

#### Scenario: primary-owned active changes do not block a task closeout review

- GIVEN the primary branch already contains multiple active OpenSpec change directories
- AND a task branch does not change those active change directories
- WHEN task closeout audit evaluates the task branch
- THEN the task branch MUST NOT receive `multiple_active_changes` solely because those primary-owned
  active changes are visible in the worktree

#### Scenario: root workflow docs do not count as active changes

- GIVEN a task branch changes direct workflow documents under `openspec/changes/`
- AND it does not change more than one active change directory
- WHEN task closeout audit evaluates the task branch
- THEN the task branch MUST NOT receive `multiple_active_changes` solely because those root workflow
  documents are under `openspec/changes/`
