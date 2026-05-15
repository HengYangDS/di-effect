# Design: complete-transition-gates-1-4

---

## Context

Current documentation evidence:

- `openspec/specs/kernel/spec.md` requires governance and capability rails to share one transition
  grammar and mental model.
- The same spec requires pack discovery, static profile explanation, and profile template rendering.
- Current Gate A outputs must stay honest about unsupported mutation, block, auto, rollback, provider
  execution, provider persistence, and proof execution.

Current code evidence:

- `TransitionProfile`, `TransitionPackManifest`, `TransitionPlan`, `TransitionRun`, and
  `TransitionOutcome` already exist as provider-neutral contracts.
- `transition_packs.catalog` owns current pack discovery.
- `transition_packs.explain` already loads external governance and shared `TransitionProfile` JSON.
- `transition_packs.templates` renders shared profile JSON from current packs.
- Existing external governance runtime remains the concrete governance-specific execution path;
  the unified transition run added here is a constrained provider-neutral run projection.

---

## Decisions

- Keep all new behavior in `di_effect_tooling.repo.transition_packs` except the additive
  `TransitionProfile.pack_id` contract field.
- Add a single selector module so explain, check, plan, run, and templates share pack resolution.
- Treat Gate B planning as provider-neutral transition contract construction from profile + pack
  fields. Capability-specific rich compilation remains owned by capability packages.
- Treat Gate C unified run as a controlled observe/advise run record over the plan. It builds
  `TransitionRun` and `TransitionOutcome` without proof execution or provider persistence.
- Add `profile-check` as the low-token CI/agent surface over the same explanation diagnostics.

---

## Phase Completion Criteria

- Phase 1 completes when profile templates can be selected by rail, explain payloads include next
  actions, and `profile-check` is registered and tested.
- Phase 2 completes when shared profiles carry first-class `pack_id` and all pack selection goes
  through one selector helper.
- Phase 3 completes when `transition plan` emits a stable provider-neutral plan payload for external
  governance and shared capability profiles.
- Phase 4 completes when `transition run` emits a stable run/outcome payload for observe/advise,
  rejects unsupported modes, and records that proof/provider/mutation side effects did not execute.

---

## Risks / Trade-offs

- The unified run does not replace governance `external-run`; it is the common controlled
  transition run projection. This avoids overclaiming provider/proof support.
- Shared capability plans are structural plans, not compiled provider artifacts. Rich capability
  compilation stays in data/orchestration packages.
- Adding `pack_id` to `TransitionProfile.to_dict()` is additive, but tests and consumers must
  tolerate the new field.
