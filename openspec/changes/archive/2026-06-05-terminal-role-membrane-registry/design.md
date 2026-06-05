# Design: Terminal Role Membrane Registry

---

## Context

The shared `FrameworkRoleMembrane` contract owns the reusable row shape. The terminal architecture
contract helper still owns the selected terminal row data, which keeps the helper large and makes
framework choices harder to audit. BP-034 Phase 4 calls for machine-readable role membrane records
and deletion tests across the selected mature framework roles.

---

## Goals / Non-Goals

**Goals:**

- Move terminal selected role membrane rows into a concrete `terminal_role_membranes` module.
- Expand required terminal role membrane ids to cover the BP-034 Phase 4 framework set.
- Preserve target-design status and deletion-test facts for every selected framework row.

**Non-Goals:**

- No backend execution, network IO, or provider SDK integration.
- No new dependency declarations.
- No current-support promotion.
- No global provider registry.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `provider-boundaries` owns framework membrane admission and selected-backend boundary rules.

- Repo-local extensions retained:

  - Terminal architecture helpers remain the repo-local producer of terminal target records.
  - Shared `FrameworkRoleMembrane` remains the reusable contract row type.

- Rejected parallel workflow:

  - A second flat provider registry would duplicate role-membrane truth and imply activation.

---

## Decisions

- Extract row ownership, not validation ownership: terminal rows move to `terminal_role_membranes`,
  while shared validation stays in `di-effect-contracts`.
- Keep support status at `target-design`: rows document membrane admission facts only.
- Include QueryIR and EvidenceIR framework anchors: Ibis, SQLGlot, Substrait, OpenTelemetry, and
  related engines are terminal target names and need deletion-test posture before promotion.

---

## Risks / Trade-offs

- Larger terminal payload: more rows appear in projections. Mitigation: rows are compact metadata
  and bounded refs.
- Framework-name overclaim: added names could be mistaken for support. Mitigation: validation keeps
  terminal rows target-design unless promotion evidence is explicit.

---

## Migration Plan

- Add terminal role membrane registry module.
- Update terminal contract imports and validation to use the registry module.
- Add tests for required ids, target-design status, and selected framework coverage.
- Archive the OpenSpec change and run focused validation.

---

## Open Questions

- None for this slice.
