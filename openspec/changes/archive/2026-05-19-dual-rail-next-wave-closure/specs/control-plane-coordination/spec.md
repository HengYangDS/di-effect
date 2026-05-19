# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Agent Awareness Surfaces Materialize Relevant Parallel Work

Control-plane read surfaces MUST collapse shared events, leases, task relations, and handoff state
into agent-centric coordination awareness so parallel agents can see relevant foreign activity
without scanning the full board or relying on chat-local memory.

#### Scenario: coordination status reports bounded history policy

- GIVEN coordination state includes worktrees, OpenSpec changes, long-run checkpoints, artifacts, or
  archived history
- WHEN `di-effect repo autonomy coordination-status --output json` is emitted
- THEN the payload MUST include a bounded-history section with row limits, archive refs, summary
  strategy, and deep context commands
- AND stale or archived state MUST be referenced through archive refs rather than embedded as full
  historical text
- AND the bounded-history section MUST be read-only and MUST NOT delete or mutate coordination
  history
