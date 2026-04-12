# Cross-Dialog Continuity Protocol

- **Status**: Active
- **Last Updated**: 2026-04-12
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Guarantee recoverable execution when work moves across separate chat sessions, operators, or agent instances.

______________________________________________________________________

## Required Artifacts

- `var/evidence/rollout/checkpoints/` for structured checkpoint snapshots.
- `var/evidence/rollout/handoffs/` for concise human-readable handoff records.
- task-scoped handoff JSON under the local agents runtime handoff directory.
- task execution registry records under the local agents runtime state directory as compatibility
  mirrors of the same continuity kernel.
- OpenSpec references for every accepted design or scope change.

______________________________________________________________________

## Checkpoint Contract

Each checkpoint JSON projection must include:

- metadata: timestamp, owner, branch, active stage, current status
- work ledger: in-progress items, blocked items, next item to execute
- spec ledger: touched spec/decision/change docs and pending updates
- validation ledger: latest gate results, failures, evidence links
- `transition_capsule`: one shared continuity kernel with actor, branch, subject identity, execution
  identity when present, last step, next action, blockers, recovery commands, refs, and rollback
  hint

Missing fields invalidate the checkpoint.

______________________________________________________________________

## Handoff Contract

Each handoff boundary must include:

- last completed step
- current blockers and owners
- exact next command or action
- expected output artifact path
- rollback hint for the in-progress step

Task-scoped handoff JSON and rollout checkpoint JSON both embed the same `transition_capsule`.
Execution registry records mirror that same capsule so runtime recovery can read continuity state
without reparsing markdown or duplicating semantics in legacy handoff fields.
Markdown handoff files are human-readable renderings of that continuity state, not a second truth
source.
The durable handoff locator is the JSON ref only. Markdown refs are compatibility residue, and the
JSON locator must stay durable because the local agents runtime may be externalized through
`AGENTS_DIR` instead of living under one repo-relative default path.

______________________________________________________________________

## Execution Cadence

- Create one checkpoint before and after each major stage transition.
- Create one handoff record at every session boundary.
- Refresh OpenSpec links whenever scope changes.

______________________________________________________________________

## Recovery Procedure

1. Read latest checkpoint and handoff records.
1. Validate branch and gate status match the recorded state.
1. Reconcile divergence before new edits.
1. Resume from the explicit next action only.

______________________________________________________________________

## Failure Handling

- If checkpoint and repo state diverge, stop and create a divergence note.
- If evidence paths are missing, mark checkpoint invalid and regenerate.
- If unresolved blockers exceed one session boundary, escalate to architecture owner.

______________________________________________________________________

## Acceptance Criteria

- A new session can reconstruct stage, blockers, and next action in less than 10 minutes.
- Recovery does not rely on hidden chat memory.
- All critical actions are traceable to checkpoint and handoff records.
