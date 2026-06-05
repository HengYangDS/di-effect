# Change: Harness Context Proof Refs

---

## Why

The harness surface map already records conversation constraints, first-principles completeness
tests, and coverage findings, but the completeness and coverage rows do not yet carry explicit
repository-local proof refs. That leaves the strongest "full context covered" judgments as readable
claims rather than directly auditable evidence rows.

## What Changes

- Require completeness-test and coverage-finding rows to carry repository-local `proof_refs`.
- Project those proof refs through the read-only status report JSON and human CLI output.
- Keep the surface map as the source of truth; no runtime state, tracked generated report, or new
  lifecycle authority is introduced.

## Non-Goals

- Do not create a generated harness map source.
- Do not change OpenSpec lifecycle authority.
- Do not touch other task branches or worktrees.
