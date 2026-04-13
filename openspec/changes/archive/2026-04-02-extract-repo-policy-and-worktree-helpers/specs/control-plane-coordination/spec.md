# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Task And Integration Worktree Bootstrap Reuse Shared Path And Upstream Helpers

Task and integration worktree bootstrap surfaces MUST centralize linked-worktree target-path
conflict detection and accidental integration-upstream clearing through one shared helper layer so
local-first coordination semantics stay aligned.

#### Scenario: task and integration bootstrap share target-path conflict checks

- GIVEN task or integration bootstrap evaluates a candidate linked-worktree path
- WHEN that path is already bound to another non-empty worktree location
- THEN both surfaces MUST apply the same target-path conflict semantics
- AND both surfaces MUST reject the conflicting path with equivalent remediation

#### Scenario: task and integration bootstrap share upstream-clearing semantics

- GIVEN task or integration bootstrap repairs branch metadata
- AND the branch accidentally points its upstream at `dev` or `origin/dev`
- WHEN upstream repair runs
- THEN both surfaces MUST use the same upstream-target detection and clearing semantics
- AND ordinary task or integration status MUST remain isolated from integration-branch
  ahead/behind noise
