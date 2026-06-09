# Design: Mutation Readiness Preflight Gate

---

## Context

`system/tao.md` defines transitions as governed movements that must be proven through inscription
and Chronicle evidence. `docs/operations/blueprint/bp-033-dual-rail-architecture-and-roadmap.md`
states that current LTS governance is planning plus observe/advise/local proof closure, not a
mutation runtime. The existing mutation preflight module already blocks mutation, but it does not
separate the blocking reasons into promotion gates that follow-up code and agents can consume.

The implementation owner stays in the existing transition pack mutation preflight projection. That
module is already read-only and called by controlled transition runs, so extending it keeps one
semantic owner for preflight readiness.

---

## Goals / Non-Goals

**Goals:**

- Model mutation promotion readiness as explicit fail-closed gate facts.
- Keep the command and controlled-run integration read-only and blocked by default.
- Make dirty peer, missing rollback, missing evidence, disallowed scope, and happy-path behavior
  testable without adding provider execution.

**Non-Goals:**

- Execute mutation, provider backends, rollback, block mode, auto mode, or target data engines.
- Add a second preflight module, command alias, or compatibility wrapper.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - `di-effect repo openspec check change-completeness` for proposal/task/spec discipline.
  - Transition pack profile-flow preflight projection for current LTS runtime posture.

- Rejected parallel workflow:

  - A new mutation runtime owner is rejected because current LTS has no mutation execution closure.
    The existing preflight projection can own readiness without implying execution support.

---

## Decisions

- Extend `kernel` rather than add a new capability because the invariant is transition readiness
  over the shared kernel, not a separate governance product.
- Keep gate inputs as structured projection data. Missing inputs block readiness; supplied test or
  future caller inputs can prove readiness without causing side effects.
- Preserve provider membrane checks as one gate. Even if coordination, rollback, evidence, and scope
  gates pass, current LTS provider membranes still block mutation unless explicitly modeled as
  supporting execution, persistence, mutation, and rollback.
- Keep the CLI read-only. It reports the gate and exits nonzero when blocked unless
  `--allow-blocked` is supplied.

---

## Risks / Trade-offs

- More detailed blockers may look like partial mutation support. Mitigation: payload fields keep
  `mutation_executed=false`, current provider membranes remain blocked, and OpenSpec/spec text
  explicitly excludes runtime mutation.
- Gate inputs are current-LTS projection data rather than a live control-plane mutation lock. This
  is intentional for current LTS and keeps the surface usable by tests and future callers without
  creating hidden authority.

---

## Migration Plan

- Add the structured gate builder behind the existing mutation preflight payload.
- Add focused tests for each required blocker and a synthetic happy path.
- Validate OpenSpec, unit tests, and runtime floor portability for the touched package surface.

---

## Open Questions

- None for current LTS. Live coordination/lease acquisition can be wired into this gate only after a
  future governed mutation runtime slice exists.
