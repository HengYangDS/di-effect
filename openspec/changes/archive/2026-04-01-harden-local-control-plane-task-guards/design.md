# Design: Harden local control-plane task guards

## Context

`integration/dev` already exists to serialize post-task replay into the canonical integration path,
and the previous visibility change already made the local-vs-authority split explicit. The next
defect class sits inside the local mutation plane itself: ambiguous blocked state and unsafe claim
entry.

This change stays local-first. It does not introduce hidden `YouTrack` writes from the everyday
`agents` CLI path.

______________________________________________________________________

## Decisions

1. Keep provider mutation explicit and separate.
   The repository already has `YouTrack` adapters and mirror/probe scripts. They remain opt-in
   execution paths. The main `agents` lifecycle keeps one mutation plane: local runtime state under
   `var/tools/agents/*`.
1. Validate blocked state at the point of entry.
   `blocked` without reason is rejected for both task intake and task status transitions.
1. Fail closed before overlapping work starts.
   Claim acquisition now loads current claims and coordination analysis before writing the lease.
   Same-checkout foreign active claims and foreign active overlap without valid shared ownership are
   both blocking conditions.
1. Preserve valid shared collaboration.
   Intentional overlap remains allowed only when tasks declare the same shared files and resolve to
   one `shared_file_owner_task_id`.

______________________________________________________________________

## Consequences

- Pre-flight and in-flight coordination get stricter without changing the repo's local-first model.
- The multi-agent and multi-worktree flow is safer, but still not "perfect end-to-end": external
  authority can still drift from local runtime until an explicit provider mirror or projection step
  runs.
- The next meaningful increment, if desired, is not hidden provider mutation. It is one explicit
  opt-in projection surface that reuses the existing provider adapters and produces auditable drift
  reports.
