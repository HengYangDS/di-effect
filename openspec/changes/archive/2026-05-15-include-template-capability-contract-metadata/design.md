# Design: include-template-capability-contract-metadata

---

## Fact Boundary

This slice starts from `dev` at `4faf0a213`, after capability contract projection and contract-based
profile diagnostics landed. The profile-template surface is static rendering only; it does not write
files, run proofs, execute providers, publish projections, or mutate repositories.

---

## Decision

When a generated transition profile selects a capability pack, copy a compact subset of the selected
`CapabilityPackContract` into profile metadata:

- contract id;
- runtime-plan boundary;
- required and optional profile fields;
- current LTS closure;
- downstream boundaries.

This makes generated profiles self-describing for humans and bounded agent continuation. Governance
templates do not receive capability metadata.

---

## Evidence

Documentation evidence:

- `openspec/specs/data-platform/spec.md` requires capability-pack entries and profile checks to
  expose current-LTS authoring contracts.
- `openspec/specs/agent-surface-contracts/spec.md` requires bounded continuation refs instead of
  large context payloads.

Code evidence:

- `di_effect_contracts.repo.transitions.runtime.context.capability_packs` exposes the contract
  projection.
- `di_effect_tooling.repo.transition_packs.templates` already owns static profile template metadata.

---

## Non-Goals

- No provider execution or proof execution.
- No mutation, rollback, block, or auto mode.
- No target backend claim.
- No change to profile template defaults.

---

## Validation Plan

- Add tests for generated capability metadata.
- Add tests for summary contract output.
- Run focused template tests, runtime-floor compatibility, ruff, OpenSpec validation, and CLI
  checks.
