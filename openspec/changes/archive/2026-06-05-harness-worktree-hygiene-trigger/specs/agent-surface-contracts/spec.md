# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions, deferred design
questions, and review triggers machine-readable instead of leaving future harness work as prose-only
notes.

#### Scenario: harness map carries dirty handoff worktree review trigger

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN the map MUST include the `dirty-handoff-worktree-residue` review trigger row
- AND that row MUST route to the `task-worktrees` owner surface
- AND that row MUST carry repository-local proof refs
- AND the trigger MUST NOT inspect, mutate, or delete unrelated task worktrees
