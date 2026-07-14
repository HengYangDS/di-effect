# Design: Execution Capsule Dual Rail Status

---

## Context

The readiness capsule already identifies `mutation-gate-promotion` and
`capability-pack-generalization`. After the prior slices, those ids need landed status rather than
remaining implementation prompts. The global execution capsule is the bounded continuation surface,
so it should use that status before selecting the next action.

---

## Goals / Non-Goals

**Goals:**

- Add machine-readable `implementation_status`, evidence refs, and blocker refs to readiness slices.
- Make execution capsule next-action selection skip landed current-LTS slices.
- Expose bounded coordination summary facts without embedding full coordination history.

**Non-Goals:**

- Execute proofs, providers, mutations, rollback, branch operations, or extraction corpus mutations.
- Declare target topology current support.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - Transition readiness capsule as the compact rail-specific status owner.
  - Global execution capsule as the bounded agent continuation owner.

- Rejected parallel workflow:

  - A separate progress tracker is rejected because readiness and execution capsules already own
    this continuation state.

---

## Decisions

- Store landed status in readiness slice rows, not in prompt text or long-run chat state.
- Keep remaining blockers explicit: mutation remains blocked by provider/rollback/mutation runtime
  support; target topology remains deferred.
- When both rail slices are landed, choose actionable extraction corpus slices before human
  escalation.

---

## Risks / Trade-offs

- A landed governance slice could be mistaken for mutation support. Mitigation: the slice status is
  `landed-current-lts-gated`, and blockers remain explicit.
- Additional capsule fields increase JSON size. Mitigation: only compact counts/status/refs are
  included; deep payloads stay behind command refs.

---

## Migration Plan

- Add status/evidence fields to readiness slices and capsule pack refs.
- Update execution capsule next-action selection and summary refs.
- Validate focused readiness/execution capsule tests and runtime floor portability.

---

## Open Questions

- None for current LTS.
