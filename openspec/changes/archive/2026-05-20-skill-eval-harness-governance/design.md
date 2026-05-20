# Design: Govern Skill Eval Harnesses

---

## Context

The current skill system separates the skill body, host-facing interface metadata, activation
coverage contracts, and evidence-mined opportunity rows. That separation is healthy, but it does not
yet encode repeatable examples for "this skill should trigger", "this skill should not trigger",
"this neighboring workflow owns the boundary", or "these commands prove closure".

---

## Decisions

- Add `skills/<skill>/eval.yaml` beside `SKILL.md`, outside the neutral interface subdirectory,
  because `skills/<skill>/agents/interface.yaml` is the only canonical machine interface there.
- Keep eval contracts behavioral:

  - `positive_activation` proves expected activation.
  - `negative_activation` proves non-activation.
  - `boundary_activation` proves neighboring workflow boundaries.
  - `closure_validation` names deterministic closeout commands.

- Validate eval contracts through the existing skill-opportunity scanner so portfolio drift,
  evidence opportunities, and behavior-proof gaps converge in one report surface.
- Require eval contracts only for meta-skill or skill-evaluation guidance in this slice. This keeps
  high-blast-radius guidance testable without creating premature boilerplate for every skill.

---

## Alternatives Considered

- Put eval contracts beside the neutral skill interface. Rejected because repo governance reserves
  that subdirectory for one interface surface.
- Add a second activation registry. Rejected because activation coverage already has an SSOT in
  `.config/tooling/repo/skill_activation_contracts.toml`.
- Require eval contracts for all skills immediately. Rejected because the repository needs a
  governed mechanism and first adopter before broad rollout pressure.

---

## Validation

- Unit tests cover missing eval contracts for meta-skill guidance, malformed eval contracts, and a
  clean eval contract.
- `di-effect repo opportunity skill-scan --check` verifies the live portfolio has no open eval rows.
- Skill activation, backend-neutral surface, docs, OpenSpec, and layout gates validate the changed
  surfaces.
