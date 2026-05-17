# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Agent-facing continuation tooling MUST support tracked design-prep resolution decisions so bounded
terminal queues can shrink through audited absorb/reject/defer/review outcomes without mutating the
retained design-prep worktree.

#### Scenario: design-prep resolutions close queued paths without mutating the quarry

- GIVEN a design-prep terminal account has queued paths
- AND tracked resolution decisions exist for some paths
- WHEN an agent invokes `di-effect repo task-branch design-prep-resolutions`
- THEN the command MUST write a read-only resolution report with decision counts, applied counts,
  stale decision counts, and blocking validation errors
- AND `di-effect repo task-branch design-prep-terminal` MUST apply valid resolution decisions to
  terminal dispositions
- AND `di-effect repo task-branch design-prep-slices` MUST reflect those terminal dispositions
- AND none of those commands MUST mutate worktrees, branches, OpenSpec files, or design-prep files
