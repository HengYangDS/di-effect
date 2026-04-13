# Delta for Document Lifecycle

______________________________________________________________________

## ADDED Requirements

### Requirement: Helper Inventory Surfaces Expose Canonical Git Cleanup Entrypoints

Canonical helper inventory documents MUST expose repo-standard local-first git cleanup commands
once those commands become the endorsed worktree closeout path.

#### Scenario: scripts helper inventory publishes task-ref archive cleanup

- GIVEN `python -m scripts.git.archive_task_branch_refs` is the repo-standard command for archiving
  finished local task refs before optional deletion
- WHEN maintainers refresh the canonical helper inventory for git automation
- THEN that inventory MUST list the command in the matching Git helper section
- AND the stored description MUST stay aligned with the same local-first archive-then-delete
  semantics used by the canonical runbook surfaces
- AND maintainers MUST NOT rewrite unrelated helper descriptions just to publish that entry
