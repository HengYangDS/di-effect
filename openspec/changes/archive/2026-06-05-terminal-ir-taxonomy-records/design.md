# Design: Terminal IR Taxonomy Records

---

## Context

BP-034 lists the full terminal IR taxonomy across the system and capability rails. The terminal
runtime contract has a shared `IRFamily` record type, but its default row set covers only a seed
subset. This slice closes that record gap without changing execution behavior.

---

## Goals / Non-Goals

**Goals:**

- Represent every BP-034 terminal IR family as a shared `IRFamily` row.
- Keep terminal required ids aligned with the expanded row set.
- Add tests that prove high-risk omissions such as `QueryIR`, ML, backtest, risk, service boundary,
  carrier, native hot path, and evidence records are present.

**Non-Goals:**

- No backend dependencies or adapters.
- No provider execution, network IO, warehouse execution, query execution, or native runtime.
- No broad data-platform topology rewrite.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `ir-governance` owns IR taxonomy requirements and backend ownership limits.

- Repo-local extensions retained:

  - The terminal architecture helper remains the repo-local producer of the target taxonomy row set.

- Rejected parallel workflow:

  - Creating a second taxonomy registry outside the terminal contract would split authority and
    make BP-034 harder to verify.

---

## Decisions

- Extend terminal rows in place: the shared `IRFamily` contract owns the row shape, and the terminal
  contract owns the selected terminal row set.
- Keep `ExecutionIR` as shared rail: it binds artifacts to runtime profiles across system delivery
  and capability execution.
- Keep `EvidenceIR` as shared rail: lineage, telemetry, quality, provenance, and replay refs are
  consumed by both rails.
- Preserve `QueryIR` as a capability rail family: Ibis and neighboring IR/query tools are admitted
  as relational-segment backends, not as a universal IR substrate.

---

## Risks / Trade-offs

- Larger payload: terminal projections include more rows. Mitigation: rows are compact refs and
  string tuples, not large artifacts.
- Backend-name overclaim: added names could be mistaken for support. Mitigation: support claim
  remains `target-contract-only`, and framework/provider membranes still gate promotion.

---

## Migration Plan

- Update the terminal required ids and default row set.
- Add assertions for complete taxonomy coverage and selected backend placement.
- Archive the OpenSpec change and run focused validation.

---

## Open Questions

- None for this slice.
