# Design: Repo Infra Code Relation Proof

---

## Context

The activation contract maps ordinary package work to `di-effect-code-change-implementation`, but it
also maps repo baseline enforcement implementation paths to
`di-effect-repo-infrastructure-governance`. This is a deliberate semantic overlap: the edited file
may live under `packages/` or `tests/`, while the governed subject is repo infrastructure.

---

## Goals / Non-Goals

**Goals:**

- Prove that repo baseline rule implementation remains owned by repo infrastructure governance.
- Keep code-change implementation as the supporting package/test workflow for such changes.
- Preserve the activation contract as the relation and ownership SSOT.

**Non-Goals:**

- Do not change any repo infrastructure behavior.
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

  - A new repo-infrastructure sub-skill or side registry would duplicate the existing subject owner
    and increase routing entropy.

---

## Decisions

- Add one `composition_activation` case in the `di-effect-repo-infrastructure-governance` suite,
  because the repo baseline rule is the selected subject owner.
- Name `di-effect-code-change-implementation` only as a supporting skill, because the support need
  is package/test editing discipline rather than feature ownership.
- Keep the activation contract unchanged; this batch proves an existing declared relation rather
  than changing composition semantics.

---

## Risks / Trade-offs

- Risk: The proof could be read as making all package code repo infrastructure. Mitigation: The
  prompt is limited to module-layout or policy-front-door rule implementation and the existing
  repo-infrastructure negative case still rejects ordinary package helper work.

---

## Migration Plan

- Add the proof case and live spec scenario.
- Regenerate proof artifacts when `skill-proof --check` reports drift and validate the changed
  surfaces.
- Archive the OpenSpec change after validation.

---

## Open Questions

- None.
