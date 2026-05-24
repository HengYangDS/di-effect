# Design: Workspace Control Plane Relation Proof

---

## Context

`di-effect-agent-workspace-bootstrap` owns role-matrix, provider/profile, and substrate readiness.
It explicitly does not own task truth or peer state; those route through control-plane sync-state
and task coordination. The current proof ledger already has a bootstrap composition case for MCP,
knowledge-surface, and repo-infrastructure boundaries, so this relation can be proven by extending
that case rather than creating another one.

---

## Goals / Non-Goals

**Goals:**

- Prove that control-plane task coordination is supporting readiness evidence during workspace
  bootstrap.
- Preserve workspace bootstrap as the primary owner for role-matrix and provider/profile substrate.
- Keep proof growth bounded by extending an existing composition case.

**Non-Goals:**

- Do not change runtime control-plane behavior.
- Do not make workspace bootstrap answer task-board, peer-state, or next-work questions.
- Do not mechanically prove every optional relation.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change proposal, delta spec, validation, archive, and task checklist lifecycle.

- Repo-local extensions retained:

  - `.config/tooling/repo/skill_activation_contracts.toml` remains the relation authority.
  - `.config/tooling/repo/skill_proofs.yaml` remains the single behavior proof ledger.

- Rejected parallel workflow:

  - A separate bootstrap-control-plane proof case would duplicate the existing composition case and
    increase proof ledger size without adding a distinct execution shape.

---

## Decisions

- Extend `bootstrap-profile-infra-composition` because the workflow is still one bootstrap slice:
  readiness spans role matrix, MCP projections, repo baseline evidence, governed docs, and
  control-plane sync-state.
- Name `di-effect-control-plane-task-coordination` only as a supporting skill, because task truth,
  lease lifecycle, and next-work decisions remain outside bootstrap ownership.
- Keep activation contracts unchanged; the existing may-coactivate relation is being proven, not
  redefined.

---

## Risks / Trade-offs

- Risk: Agents could keep using workspace bootstrap for task-board operations after readiness.
  Mitigation: Acceptance explicitly says control-plane is only a supporting readiness boundary and
  task lifecycle remains owned by control-plane coordination after substrate readiness.

---

## Migration Plan

- Extend the existing proof case and add the live spec scenario.
- Regenerate proof artifacts when `skill-proof --check` reports drift and validate the changed
  surfaces.
- Archive the OpenSpec change after validation.

---

## Open Questions

- None.
