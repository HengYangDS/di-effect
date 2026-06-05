# Design: Terminal Style Audit Records

---

## Context

The terminal architecture already exposes machine-readable IR-family and framework membrane rows.
BP-034 Phase 3 still requires a style audit before broad DI-Effect migration, but the audit shape is
not yet a reusable contract. Without a compact record, future work can drift back to local
judgment, scattered prose, or large rewrite attempts.

---

## Goals / Non-Goals

**Goals:**

- Define a reusable implementation-style audit record.
- Cover the six BP-034 migration surfaces: CLI, runners, services, policy, adapters, and data
  pipelines.
- Record pure core, effect-program, provider-handler, generated projection, local deletion, proof,
  and forbidden coupling facts for every surface.
- Keep terminal style audit rows in a concrete terminal module.

**Non-Goals:**

- No source scanning or automatic classification.
- No migration of existing command, service, policy, adapter, or data code.
- No runtime framework admission or optional dependency change.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `ir-governance` owns the lowering boundary from declaration through artifact, IR,
    effect-program, handler environment, result, evidence, and Chronicle fact.

- Repo-local extensions retained:

  - The terminal architecture helper owns the selected BP-034 audit row set.
  - Shared contracts own the reusable row shape and validation.

- Rejected parallel workflow:

  - A prose-only style audit or local spreadsheet would not be available to agents, tests, or future
    style gates.

---

## Decisions

- Use a shared row contract because style audit records will be useful beyond BP-034 terminal rows.
- Keep row selection separate in `terminal_style_audits` so `terminal_contract` remains a projection
  and validation surface rather than a data registry.
- Require all candidate classes named by BP-034 before broad migration starts.
- Treat the rows as target migration facts, not as proof that any surface has already been
  rewritten.

---

## Risks / Trade-offs

- Larger terminal payload: terminal projections gain six compact style audit rows. Mitigation:
  payload growth is bounded and supports agent cold starts.
- False sense of completion: an audit record could be mistaken for migrated code. Mitigation:
  OpenSpec and row names describe audit facts only, and proof closure remains a future migration
  obligation.

---

## Migration Plan

- Add shared implementation-style audit contract records.
- Add terminal BP-034 style audit row set.
- Project and validate the rows from the terminal architecture contract.
- Add tests for shared validation and terminal surface coverage.
- Archive the OpenSpec change after focused validation.

---

## Open Questions

- None for this slice.
