# Design: Control Plane Infra Relation Proof

---

## Context

The activation contract maps control-plane task state, leases, sync-state, and commit guardrails to
`di-effect-control-plane-task-coordination`. It also maps broad `.config/` and baseline wiring to
`di-effect-repo-infrastructure-governance`.

That overlap is intentional for control-plane mechanism changes that touch tracked configuration or
repo baseline surfaces. The proof ledger should make the semantic owner explicit so `.config/`
placement does not silently move coordination truth into generic repo infrastructure governance.

---

## Goals / Non-Goals

**Goals:**

- Prove that control-plane task coordination remains primary for task-state, lease, sync-state, and
  commit-guardrail mechanism work.
- Keep repo infrastructure governance as the supporting baseline/config boundary for tracked
  `.config/` or repo wiring obligations.
- Preserve the activation contract as the relation and ownership SSOT.

**Non-Goals:**

- Do not change control-plane runtime behavior.
- Do not mechanically prove every optional relation.
- Do not add a second relation registry or per-skill proof file.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change proposal, delta spec, validation, archive, and task checklist lifecycle.

- Repo-local extensions retained:

  - `.config/tooling/repo/skill_activation_contracts.toml` remains the relation authority.
  - `.config/tooling/repo/skill_proofs.yaml` remains the single behavior proof ledger.

- Rejected parallel workflow:

  - A control-plane infrastructure sub-skill or relation sidecar would duplicate existing owners and
    increase routing entropy.

---

## Decisions

- Add one `composition_activation` case in the `di-effect-control-plane-task-coordination` suite,
  because task-state and guardrail coordination are the selected semantic subject.
- Name `di-effect-repo-infrastructure-governance` only as a supporting skill, because the support
  need is baseline/config governance rather than control-plane semantic ownership.
- Keep the activation contract unchanged; this batch proves an existing declared relation rather
  than changing composition semantics.

---

## Risks / Trade-offs

- Risk: The proof could be read as making every `.config/` edit control-plane work. Mitigation: the
  prompt is limited to control-plane task state, lease, sync-state, or commit-guardrail mechanisms;
  repo infrastructure remains primary for generic baseline config changes.

---

## Migration Plan

- Add the proof case and delta spec scenario.
- Regenerate proof artifacts when `skill-proof --check` reports drift and validate the changed
  surfaces.
- Archive the OpenSpec change after validation.

---

## Open Questions

- None.
