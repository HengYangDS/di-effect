# Delta for change-lifecycle

---

## ADDED Requirements

### Requirement: Task Closeout Active Change Review Is Branch Scoped

Task closeout audit MUST base active OpenSpec change review on active change directories changed by
the task branch, not on every active change directory present in the worktree.

#### Scenario: primary-owned active changes do not block a task closeout review

- GIVEN the primary branch already contains multiple active OpenSpec change directories
- AND a task branch does not change those active change directories
- WHEN task closeout audit evaluates the task branch
- THEN the task branch MUST NOT receive `multiple_active_changes` solely because those primary-owned
  active changes are visible in the worktree

### Requirement: Repository Residue Policy Rejects Git Stash Entries

The backup/residual artifact gate MUST report existing git stash entries as repository residue, and
task-worktree retirement guidance MUST NOT present stash as a clean retirement path.

#### Scenario: stash entries are visible residue

- GIVEN the repository has one or more git stash entries
- WHEN the backup/residual artifact gate collects root issues
- THEN each stash entry MUST be reported as git stash residue
- AND task-worktree retirement guidance for dirty worktrees MUST require committing or handing off
  changes before retirement
