# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Agent-facing continuation tooling MUST expose terminal design-prep absorption queues as bounded
slices so future work can resume from stable queue ids instead of full dirty-worktree scans.

#### Scenario: design-prep terminal slices bound future absorption work

- GIVEN a design-prep terminal account has queued, deferred, closed, or review-required
  dispositions
- WHEN an agent invokes `di-effect repo task-branch design-prep-slices`
- THEN the command MUST write a read-only slice report grouped by disposition, top-level path, and
  OpenSpec requirement
- AND the default report MUST exclude closed dispositions from the active queue
- AND it MUST distinguish current-LTS actionable slices from post-LTS deferred or review-required
  material
- AND it MUST NOT mutate worktrees, branches, OpenSpec files, or design-prep files
