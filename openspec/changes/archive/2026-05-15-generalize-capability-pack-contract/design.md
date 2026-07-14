# Design: generalize-capability-pack-contract

---

## Fact Boundary

This slice starts from `dev` at `5039f7d22`, after transition readiness and readiness capsules have
landed. Current transition packs are built from tracked code:

- governance pack: `di_effect_governance.kernel.runtime_plans.build_governance_pack_manifest`
- data pipeline pack: `di_effect_data.pipeline.plan.runtime_plans.build_pipeline_pack_manifest`
- compiled orchestration pack:
  `di_effect_orchestration.runtime.compiled.runtime_plans.build_orchestration_pack_manifest`
- projection pack:
  `di_effect_orchestration.runtime.projections.runtime_plans.build_projection_bundle_pack_manifest`

The retained `task/target-design-extraction corpus` worktree remains design input only. Its useful
truth-class and target-gap discipline is already reflected in live specs. This change does not
promote P312, Pants, Dagger, SeaTunnel, DolphinDB, OpenMetadata, provider execution, provider
persistence, or mutation to current support.

---

## Decision

Introduce a small `CapabilityPackContract` projection in `di-effect-contracts`. It is not a new
runtime, and it does not replace `TransitionPackManifest`. It derives from the manifest and makes
three things explicit:

1. the authoring contract: required and optional profile fields, supported modes, and effect levels;
1. the runtime-plan boundary: current support lowers to provider-neutral transition plans and local
   proof/evidence closure;
1. the downstream boundary: target engines, schedulers, metadata portals, lineage systems, model
   registries, provider execution, and provider persistence remain outside current LTS support.

The projection lives in contracts because the authoring/runtime boundary is semantic. Tooling only
presents it through catalog, readiness, and capsule views.

---

## Evidence

Documentation evidence:

- `openspec/specs/data-platform/spec.md` requires current capability support to name repo-owned
  packs, specs, IR, compiled sources, proofs, and evidence before vendor or target-backend claims.
- `openspec/specs/kernel/spec.md` requires the dual-rail fabric to share one contract, IR, runtime
  plan, evidence, and Chronicle substrate.
- `system/tao.md` defines the shared system/governance and capability rails.

Code evidence:

- `TransitionPackManifest` and `TransitionProfile` already normalize profile and pack metadata in
  `di_effect_contracts.repo.transitions.runtime.context.profiles`.
- Pipeline and orchestration pack builders already expose subject kinds, contract ids, owner
  surfaces, entrypoint refs, effect levels, proof ids, and evidence refs.
- `di_effect_tooling.repo.transition_packs.catalog` and readiness projections already expose pack
  manifests read-only through the command plane.

---

## Non-Goals

- No provider execution or provider persistence.
- No mutation, rollback, block, or auto support.
- No target package repartition or Python floor change.
- No new command-plane alias or forwarding shell.

---

## Validation Plan

- Focused unit tests for the contract projection and rail guard.
- Catalog tests proving capability entries expose contract payloads and governance entries do not.
- Readiness tests proving payloads and capsules include bounded capability contract refs.
- runtime floor portability and OpenSpec validation before archive.
