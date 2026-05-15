# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, and capsule carriers MUST remain bounded previews with
artifact references for deep recovery.

#### Scenario: autonomy coordination status is read-only and bounded

- GIVEN a repository has task worktrees, active OpenSpec changes, or a long-run checkpoint
- WHEN an agent invokes `di-effect repo autonomy coordination-status`
- THEN the command MUST emit a bounded status projection with counts, current branch/head, dirty
  worktree summaries, active OpenSpec change ids, and the latest long-run checkpoint summary
- AND the command MUST NOT mutate control-plane state, worktrees, checkpoints, branches, providers,
  or OpenSpec files
