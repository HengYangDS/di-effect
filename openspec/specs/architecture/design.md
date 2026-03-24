# Architecture Capability Boundary

---

## Role

`architecture` owns static system shape: layer direction, package isolation, architecture
modeling, and approved runtime-loading patterns for boundary-sensitive code.

---

## Owns

- five-layer dependency direction;
- package install and isolation constraints;
- architecture modeling tool choices and outputs;
- approved runtime-loading escape hatches for boundary-sensitive integrations.

---

## Excludes

- workflow or archive governance (`governance`);
- validator execution contracts (`quality`);
- coordination and runtime orchestration behavior (`agentic`).

---

## Candidate Sub-capabilities

- `layer-boundaries`
- `architecture-modeling`
- `runtime-boundary-loading`

---

## Split Triggers

Promote a candidate when its rules need independent evolution and proof beyond the
shared architecture spec, such as a dedicated modeling lifecycle or a separate boundary gate.

---

## Merge Triggers

Keep the candidate inside `architecture` when the same code paths, proofs, and owners
continue to change together.
