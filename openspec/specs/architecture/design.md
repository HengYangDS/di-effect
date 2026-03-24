# Architecture Capability Boundary

---

## Role

`architecture` owns static system shape: layer direction, package isolation, architecture
modeling, and approved runtime-loading patterns for boundary-sensitive code.

---

## Primary Invariant

`architecture` answers questions about compile-time shape: what may depend on what,
which packages remain isolated, how the system is modeled, and which runtime-loading
escape hatches are allowed to protect static boundaries.

---

## Routing Question

Use `architecture` when the main rule is about static dependency direction, package shape,
architecture modeling, or approved boundary-sensitive loading patterns.

---

## Sub-capability Registry

| Sub-capability             | Owns when...                                                                                  | Hand off when...                                                               |
| -------------------------- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `layer-direction`          | the requirement constrains import direction or allowed compile-time dependency edges          | the question is about proving the rule in CI (`quality`)                       |
| `package-isolation`        | the requirement constrains package installability, explicit dependencies, or package shape    | the question is about workflow ownership or defaults policy (`governance`)     |
| `architecture-modeling`    | the requirement governs the modeling toolchain or the architecture model as a source of truth | the question is about generated documentation quality (`quality`)              |
| `runtime-boundary-loading` | the requirement allows or constrains dynamic loading used to preserve static boundaries       | the question is about runtime orchestration behavior after loading (`agentic`) |

---

## Excludes

- workflow and archive governance (`governance`);
- validator execution and proof thresholds (`quality`);
- control-plane coordination and runtime orchestration (`agentic`).

---

## Promotion Guidance

Promote an architecture sub-capability only when it gains its own invariant, proof lane,
and change cadence rather than being one expression of the same static-boundary contract.
Modeling and loading rules stay inside `architecture` unless they become independently
owned systems.

---

## Merge Guidance

Keep a concern inside `architecture` when the same package boundaries, proofs, and owners
continue to evolve together and a split would mostly mirror implementation layout.
