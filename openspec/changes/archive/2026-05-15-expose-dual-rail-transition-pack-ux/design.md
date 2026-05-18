# Design: expose-dual-rail-transition-pack-ux

---

## Context

Current documentation evidence:

- `openspec/specs/kernel/spec.md` requires one dual-rail governance and capability fabric where both
  rails lower through profile, pack, runtime plan, evidence, and Chronicle semantics.
- `openspec/specs/data-platform/spec.md` requires current capability-pack support to lower through
  repo-owned `PipelineSpec`, IR/CAS, compiled sources, transition plans, and evidence before
  external tools or platforms are treated as downstream projections.
- Path:

  ```text
  docs/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
  ```

  defines `Tao + Subject + Transition + Chronicle` as the shared kernel.

- `docs/dec/accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md` prefers
  shared kernels and deletion of duplicate local explanation surfaces.

Current code evidence:

- Path:

  ```text
  packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/profiles.py
  ```

  owns `TransitionProfile` and `TransitionPackManifest`.

- `packages/di-effect-governance/src/di_effect_governance/kernel/runtime_plans.py` owns the
  governance pack manifest.
- `packages/di-effect-data/src/di_effect_data/pipeline/plan/runtime_plans.py` owns the data pipeline
  capability pack manifest.
- `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compiled/runtime_plans.py`
  owns the compiled orchestration capability pack manifest.
- Path:

  ```text
  packages/di-effect-orchestration/src/di_effect_orchestration/runtime/projections/runtime_plans.py
  ```

  owns the orchestration projection capability pack manifest.

---

## Goals / Non-Goals

**Goals:**

- Give humans and agents one command to discover current governance and capability packs.
- Keep the public mental model at `Declare -> Compile -> Run -> Prove -> Evolve`.
- Reuse existing pack builders rather than adding a parallel registry or framework.
- Keep the catalog honest about current LTS support and target-only material.

**Non-Goals:**

- Do not create a second runtime, pack DSL, or capability framework.
- Do not execute capability packs from the catalog.
- Do not enable mutation, auto, rollback, provider execution, or provider persistence.
- Do not change the Python floor or package topology.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change expose-dual-rail-transition-pack-ux`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - `di-effect repo openspec check change-completeness`
  - command-plane registry routing through
    `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Rejected parallel workflow:

  - A new pack registry file or second DSL is rejected. The current canonical pack builders already
    own the pack truth. The new catalog is a projection over those builders.

---

## Decisions

- Add `di_effect_tooling.repo.transition_packs.catalog` as the command-plane discovery owner. The
  tooling package already depends on governance, data, and orchestration packages, so it can gather
  pack manifests without inverting dependency direction.
- Keep `di_effect_tooling.repo.transition_packs.__init__` boundary-only. Callers import concrete
  modules directly.
- Expose `di-effect repo transition packs` as one callable command. It supports `--output json`,
  `--output summary`, `--rail`, and `--pack` so first-contact discovery remains compact.
- Use a schema version on the catalog payload. This makes it safe for agents and future MCP surfaces
  to consume without scraping summary text.
- Report the shared mental model in both JSON and summary output. The command explains one
  transition grammar without requiring users to know internal package topology.

---

## Risks / Trade-offs

- A catalog can be mistaken for execution support. Mitigation: payload and summary mark the catalog
  as discovery-only, and specs say it must not imply provider execution.
- Importing pack builders can surface dependency drift. Mitigation: the tooling package already
  declares these package dependencies, and tests import every registered pack entry.
- The catalog is static for now. Mitigation: static projection is preferable until pack execution,
  plugin loading, and target topology gates are explicitly designed.

---

## Migration Plan

- Add the transition pack catalog and CLI.
- Register the command-plane group and command.
- Add focused unit and CLI tests.
- Update live specs through OpenSpec archive after validation.

---

## Open Questions

- Should a follow-up Gate B command compile external capability-pack profile files into transition
  plans, or should that first land as Python API over the current LTS data/orchestration gold path?
