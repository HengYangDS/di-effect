# Design: Quant Capability Profile Proof

---

## Context

`openspec/specs/data-platform/spec.md` now requires quant profile output to expose capability
contract and runtime-plan lowering refs without target backend execution. The existing transition
profile flow already supports local filesystem apply closure, so the narrowest proof is a focused
unit test over the quant scenario template.

---

## Goals / Non-Goals

**Goals:**

- Prove quant-data-platform scenario local apply produces workcell/evidence refs.
- Keep provider execution, mutation, and target engine execution false.

**Non-Goals:**

- Execute target engines or providers.
- Add new runtime behavior.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - Existing transition profile flow tests as proof closure.

- Rejected parallel workflow:

  - A new example runner is rejected; the current profile flow already owns the proof path.

---

## Decisions

- Override the scenario proof command with a lightweight local Python command so the test proves
  closure mechanics without recursively running a larger suite.
- Assert target backend metadata remains `unsupported-current-lts`.

---

## Risks / Trade-offs

- The proof uses a lightweight command rather than real quant engine execution. This is intentional
  and matches current-LTS support boundaries.

---

## Migration Plan

- Add the focused test and archive the OpenSpec delta.

---

## Open Questions

- None.
