# control-plane-coordination Delta

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, status JSON, and capsule carriers MUST remain bounded
previews with artifact references for deep recovery. Agent-facing continuation tooling MUST also
expose archived extraction evidence state as bounded, read-only evidence that can be mined without
merging the retained worktree. Task convergence profiles, status task payloads, and awareness task
reports MUST expose typed completion claims as bounded projections over existing closeout,
Chronicle, public-ref, and remote-CI proof evidence rather than as a new lifecycle authority.

#### Scenario: completion-claim Chronicle fixtures use canonical JSONL boundaries

- GIVEN tests synthesize Chronicle rows for task convergence completion-claim projections
- WHEN those fixtures write JSONL evidence files
- THEN they MUST use the canonical test JSONL writer helpers
- AND they MUST NOT compose JSON strings with direct text-boundary file writes
