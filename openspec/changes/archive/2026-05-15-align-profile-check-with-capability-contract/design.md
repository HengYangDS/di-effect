# Design: align-profile-check-with-capability-contract

---

## Fact Boundary

This change starts from `dev` at `23a219cf0`, after current-LTS capability pack contracts landed.
The current contracts are projections over existing `TransitionPackManifest` objects. They are
read-only and do not execute providers, proofs, filesystem adapters, branch operations, or
mutations.

---

## Decision

Use the selected `CapabilityPackContract` as the diagnostic authority for shared capability
profiles. If the selected pack is a capability pack, profile explanation checks only fields named by
the contract's `required_profile_fields`. Optional fields such as proof ids, command refs, evidence
sinks, and root refs remain useful defaults but no longer create warning status by themselves.

Governance and external-governance profiles keep their existing diagnostics. They do not use a
capability contract.

---

## Evidence

Documentation evidence:

- `openspec/specs/data-platform/spec.md` now requires capability-pack entries to expose authoring
  contracts before current support claims are made.
- `openspec/specs/agent-surface-contracts/spec.md` requires bounded capsule layers and compact refs
  for agent continuation.

Code evidence:

- `di_effect_contracts.repo.transitions.runtime.context.capability_packs` exposes the current-LTS
  capability pack contract projection.
- `di_effect_tooling.repo.transition_packs.explain` already owns static profile diagnostics.
- `di_effect_tooling.repo.transition_packs.profile_flow.check_cli` already owns compact check JSON.

---

## Non-Goals

- No provider execution or proof execution.
- No mutation, rollback, block, or auto mode.
- No profile-template shape change.
- No target-backend support claim.

---

## Validation Plan

- Add tests for a minimal capability profile that is ready under its selected contract.
- Add tests for missing contract-required fields.
- Add tests that profile-check JSON includes the compact contract ref.
- Run focused tests, runtime-floor compatibility, ruff, OpenSpec validation, and CLI checks.
