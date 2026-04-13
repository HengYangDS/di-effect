# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Primary Checkout Stays Coordination-Only For Tracked Commits

The primary checkout MUST remain the shared coordination root on the integration branch and MUST
NOT be used to create tracked repository commits through ordinary commit, `cherry-pick`, merge
commit, or rebase-created commit entrypoints. Agent-facing tracked workflow instructions and thin
host adapters MUST redirect tracked repo changes into linked task worktrees before implementation
continues and MUST mirror the tracked branch-role contract for local versus remote publication.

#### Scenario: tracked entrypoints preserve local-only branch roles

- GIVEN tracked agent or host entrypoint guidance tells contributors how to perform tracked repo
  changes
- WHEN the local agent-guide contract is validated
- THEN those entrypoints MUST state that `task/*` and `integration/*` remain local-only branches
- AND they MUST identify `submit/*` as the only developer-publishable remote review branch
- AND they MUST direct remote review publication to
  `python -m scripts.git.export_submit_branch task/<task-id> --push`
- AND they MUST direct local closure to
  `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`
