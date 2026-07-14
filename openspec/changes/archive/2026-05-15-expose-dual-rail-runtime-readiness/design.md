# Design: expose-dual-rail-runtime-readiness

---

## Context

Documentation evidence:

- `openspec/specs/kernel/spec.md` defines one DI+Effect governance and capability fabric sharing
  profile, pack, runtime-plan, evidence, and Chronicle semantics.
- `openspec/specs/data-platform/spec.md` requires quant/data-platform support claims to lower
  through current repo-owned pipeline, IR, orchestration, transition, proof, and evidence paths
  before vendor or target backends are claimed as current support.
- `docs/operations/agentic-workspace.md` frames agentic continuation as bounded checkpoints,
  workcells, capsules, and proof refs rather than chat-local memory.
- `openspec/changes/archive/2026-05-15-expose-dual-rail-transition-pack-ux/design.md` rejects a
  second pack registry and establishes the current pack catalog as a projection over canonical pack
  builders.

Code evidence:

- `di_effect_contracts.repo.transitions.runtime.context.profiles` owns `TransitionProfile` and
  `TransitionPackManifest`.
- `di_effect_contracts.repo.transitions.runtime.context.providers` owns provider membrane status.
- `di_effect_tooling.repo.transition_packs.catalog` already gathers the current governance and
  capability pack manifests.
- `di_effect_tooling.repo.transition_packs.profile_flow.running` and
  `di_effect_contracts.repo.transitions.runtime.context.workcells` already project controlled runs
  into compact workcells and agent capsules.

---

## Decisions

- Add `di_effect_tooling.repo.transition_packs.readiness.projection` as the read-only projection
  owner. Readiness is not a new runtime or registry; it is derived from current pack manifests and
  provider membranes.
- Add `di-effect repo transition readiness` as the human/agent entrypoint. It supports
  `--output json|summary`, `--rail`, and `--pack` so it can serve both broad planning and narrow
  continuation.
- Keep the payload honest about current support:

  - profile/check/plan/run/workcell support is current for both rails,
  - local filesystem apply closure can run explicit proof/evidence/Chronicle/projection side
    effects,
  - provider execution, provider persistence, mutation, rollback, block, and auto remain
    unsupported,
  - P312 and target backends stay target design until a governed activation gate changes current
    support.

- Include next implementation slices in the payload so long-running agents can continue from one
  compact card without rereading the full design history.

---

## Boundary

This change does not execute transition profiles, proofs, providers, or mutations. It does not scan
projects. It does not inspect `extraction corpus` file contents at runtime. The extraction corpus
branch remains a retained planning extraction corpus; readiness only records the target-boundary
categories that are already codified in live specs and current pack manifests.

---

## Rejected Options

- A static roadmap document only: rejected because agents need a machine-readable continuation
  surface.
- A second YAML registry of packs or target tools: rejected because pack truth already lives in
  canonical pack builders.
- Promoting target backends into the catalog as disabled pack entries: rejected because that makes
  target design look like current support.

---

## Validation Plan

- Unit-test the readiness payload, rail filtering, summary output, and unsupported action posture.
- Add CLI help coverage for `repo transition readiness`.
- Run focused transition-pack tests, CLI command tests, ruff, runtime-floor compatibility, OpenSpec
  validation, and registry checks.
