# Design: Capability Pack Authoring Contract

---

## Context

BP-033 and `openspec/specs/data-platform/spec.md` both require capability packs to start from the
current PipelineSpec/IR/CAS/orchestration lowering path before any target backend is claimed.
`CapabilityPackContract` already owns the compact contract projection used by catalog, readiness,
templates, and profile checks, so it is the narrowest owner for the missing authoring lifecycle
refs.

---

## Goals / Non-Goals

**Goals:**

- Make the current LTS capability authoring lifecycle explicit: declare -> compose -> validate ->
  evidence -> lower-runtime-plan.
- Reuse pack manifests and existing runtime-plan lowering functions as the source of refs.
- Carry compact refs into agent-facing surfaces without embedding large manifests.

**Non-Goals:**

- Execute target backends, providers, schedulers, metadata portals, or model registries.
- Introduce a separate capability registry or wrapper layer.
- Change the current runtime line support boundary.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - `CapabilityPackContract` as the repo-owned compact capability authoring projection.
  - Transition pack catalog/readiness/template/check surfaces as bounded agent-facing projections.

- Rejected parallel workflow:

  - A new authoring registry is rejected because pack manifests already carry subject kinds, profile
    fields, modes, effects, proof ids, evidence refs, and lowering entrypoints.

---

## Decisions

- Extend the existing contract with additive fields only: `authoring_stages`, `composition_refs`,
  `validation_refs`, and `runtime_plan_lowering_refs`.
- Derive lowering refs from manifest entrypoints containing runtime-plan builders. If a pack lacks a
  specific lowering function, retain the provider-neutral runtime-plan boundary as the fallback ref.
- Keep quant/data-platform proof in the existing scenario/template/profile-check path. The proof
  demonstrates support output, not backend execution.

---

## Risks / Trade-offs

- Additive JSON fields can grow payloads. Mitigation: readiness/profile-check use compact refs, not
  full manifests or logs.
- Runtime-plan lowering refs are string refs rather than import execution. This is correct for
  current LTS because authoring/check surfaces must remain side-effect free.

---

## Migration Plan

- Extend the contract projection and downstream compact refs.
- Add focused contract/readiness/template/profile-check tests.
- Archive the OpenSpec change into the live data-platform spec.

---

## Open Questions

- None for current LTS. Target backend activation remains deferred to a post-LTS governed topology
  gate.
