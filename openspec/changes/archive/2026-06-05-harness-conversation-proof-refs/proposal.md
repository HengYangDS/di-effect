# Change: Harness Conversation Proof Refs

---

## Why

Conversation constraints are the highest-level record of what this AI chat required from the
agent-harness work. They name coverage surfaces through `covered_by`, but do not carry direct proof
refs. That leaves "full conversation context coverage" partly as a map claim instead of an auditable
evidence row.

## What Changes

- Require every conversation-constraint row to carry repository-local `proof_refs`.
- Project those proof refs through the read-only agent harness status JSON.
- Render those proof refs in the human status report next to the conversation constraint rows.
- Bump the derived status report schema to version 8 and keep formal schema assertions current.

## Non-Goals

- Do not create a generated status artifact.
- Do not make conversation constraints a new lifecycle authority.
- Do not change task branch publication rules or remote branch posture.
