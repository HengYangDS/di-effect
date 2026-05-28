# Proposal: Skill Convergence Strict Audit

## Why

The Phase 0 through Phase 6 convergence posture was implemented and the normal changed-scope gates
passed, but the directive-level `kernel-convergence-closure` proof found one remaining strict Ruff
modernization residual in the new convergence implementation.

This is a real closeout residual: the skill system should not be considered fully converged while
the full kernel convergence proof still rejects its implementation.

## What Changes

- Replace the remaining `.format(...)` call in the skill convergence projection with a Python
  3.12-safe f-string.
- Bind the repair to the existing proof-baseline requirement for kernel convergence blocking proof.
- Keep the change to the existing implementation surface; do not add a skill, datastore, parser
  dependency, or proof ledger.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=kernel-convergence-proof; reuse=extend; change=kernel convergence
  closeout treats strict Python modernization residuals as blocking evidence; facet:surface=skills;
  facet:lifecycle=validation

## Non-Goals

- No behavior change to skill routing, proof selection, or evidence storage.
- No new OpenSpec capability.
- No strict-audit baseline rewrite.

## Impact

- The skill convergence implementation can pass both changed-scope validation and full kernel
  convergence closure.
- Future convergence batches have a clearer proof-baseline scenario for strict Python quality
  residuals.
