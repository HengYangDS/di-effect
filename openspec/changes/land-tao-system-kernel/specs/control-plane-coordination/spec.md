# Delta: Control Plane Coordination

## ADDED Requirements

### Requirement: Program-Level Continuity Surfaces Bind The Active Slice

Tracked handoff and checkpoint surfaces MUST record the active change, active semantic slice, proof
closure, and next action so cross-chat recovery does not depend on hidden session history.

#### Scenario: handoff records active change and active slice

- GIVEN a claimed task or worktree is paused during one kernel-convergence slice
- WHEN the operator writes the tracked handoff or checkpoint artifact
- THEN the artifact MUST record the active OpenSpec change slug
- AND it MUST record the active semantic slice identifier
- AND it MUST record the exact next action required to resume that slice

#### Scenario: new session resumes the same slice without chat history

- GIVEN a new chat or new operator resumes work from tracked continuity artifacts
- WHEN they reconstruct the current state
- THEN the active change, active slice, and proof closure MUST be recoverable from tracked
  repository artifacts
- AND the workflow MUST NOT require hidden chat-local memory to decide the next step
