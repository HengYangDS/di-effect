# Cross-Dialog Continuity Protocol

- **Status**: Active
- **Last Updated**: 2026-03-09
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Guarantee recoverable execution when work moves across separate chat sessions, operators, or agent instances.

---

## Required Artifacts

- `var/evidence/rollout/checkpoints/` for structured checkpoint snapshots.
- `var/evidence/rollout/handoffs/` for concise human-readable handoff records.
- OpenSpec references for every accepted design or scope change.

---

## Checkpoint Contract

Each checkpoint must include:

- metadata: timestamp, owner, branch, active stage, current status
- work ledger: in-progress items, blocked items, next item to execute
- spec ledger: touched spec/decision/change docs and pending updates
- validation ledger: latest gate results, failures, evidence links

Missing fields invalidate the checkpoint.

---

## Handoff Contract

Each handoff document must include:

- last completed step
- current blockers and owners
- exact next command or action
- expected output artifact path
- rollback hint for the in-progress step

---

## Execution Cadence

- Create one checkpoint before and after each major stage transition.
- Create one handoff record at every session boundary.
- Refresh OpenSpec links whenever scope changes.

---

## Recovery Procedure

1. Read latest checkpoint and handoff records.
1. Validate branch and gate status match the recorded state.
1. Reconcile divergence before new edits.
1. Resume from the explicit next action only.

---

## Failure Handling

- If checkpoint and repo state diverge, stop and create a divergence note.
- If evidence paths are missing, mark checkpoint invalid and regenerate.
- If unresolved blockers exceed one session boundary, escalate to architecture owner.

---

## Acceptance Criteria

- A new session can reconstruct stage, blockers, and next action in less than 10 minutes.
- Recovery does not rely on hidden chat memory.
- All critical actions are traceable to checkpoint and handoff records.
