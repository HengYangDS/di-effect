# Change: Harness Review Trigger Proof Refs

---

## Why

Review triggers are the harness surface that decides when future agent-harness claims must re-enter
governance. A trigger without an owner surface and proof refs is still partly prose: it can describe
an action, but it cannot route accountability or show the evidence that made the trigger necessary.

## What Changes

- Require every review-trigger row to name an `owner_surface`.
- Require every review-trigger row to carry repository-local `proof_refs`.
- Project owner surfaces and proof refs through the read-only status report JSON.
- Render owner surfaces and proof refs in the human status report.
- Bump the derived status report schema to version 9 and keep formal schema assertions current.

## Non-Goals

- Do not make review triggers mutate runtime state automatically.
- Do not turn review triggers into a second residue ledger.
- Do not change task branch publication or closeout rules.
