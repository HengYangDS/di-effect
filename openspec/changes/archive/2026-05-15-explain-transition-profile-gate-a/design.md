# Design: explain-transition-profile-gate-a

---

## Context

Current documentation evidence:

- `openspec/specs/kernel/spec.md` defines the shared dual-rail transition chain and requires the
  public experience to compress internal topology into
  `Declare -> Compile -> Run -> Prove -> Evolve`.
- `openspec/specs/kernel/spec.md` also says Gate A payloads must be honest about unsupported
  mutation, block, auto, and rollback behavior.
- Path:

  ```text
  docs/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
  ```

  keeps one subject-transition kernel and one Chronicle truth boundary.

- `docs/adr/accepted/adr-032-python-portability-boundary.md` keeps current code on the current runtime line
  line until an explicit activation gate changes it.

Current code evidence:

- `di_effect_contracts.repo.governance.external.*` owns external profile value contracts.
- `di_effect_contracts.repo.governance.external.composition.build_external_transition_profile`
  already projects external profiles into `TransitionProfile`.
- `di_effect_governance.kernel.external.cli` as of 2026-05-15 loads profile JSON locally before
  runtime execution.
- `di_effect_tooling.repo.transition_packs.catalog` exposes the current transition pack catalog.

---

## Goals / Non-Goals

**Goals:**

- Let users and agents inspect one profile without running commands or writing evidence.
- Move external profile loading into one governance-owned concrete module.
- Keep profile explanation as a projection over existing profile and pack contracts.
- Keep output compact enough for agent use while preserving JSON for machines.

**Non-Goals:**

- Do not add a generic profile DSL.
- Do not execute profile commands or filesystem adapters.
- Do not enable mutation, rollback, provider execution, or provider persistence.
- Do not add P312-only syntax or target-topology packages.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change explain-transition-profile-gate-a`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - command-plane registry routing through
    `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `di-effect repo openspec check change-completeness`

- Rejected parallel workflow:

  - A separate profile schema or parser in tooling is rejected. Governance owns external governance
    profile loading; tooling owns only the command-plane explanation projection.

---

## Decisions

- Add `di_effect_governance.kernel.external.profiles` as the concrete profile JSON loader and root
  resolver. This removes duplicated JSON-to-contract logic from CLI surfaces.
- Keep `external-run` behavior unchanged, but route it through the shared loader.
- Add `di_effect_tooling.repo.transition_packs.explain` as static profile explanation. Tooling
  already depends on governance and owns command-plane projections.
- Use a stable schema version `di-effect.transition-profile.explain.v1`.
- Include `runtime_posture` and `diagnostics` in the payload. This makes unsupported actions and
  missing declarations explicit without executing anything.

---

## Risks / Trade-offs

- The first explanation command supports external governance profiles only. Mitigation: payload
  marks `profile_kind=external-governance`, and capability profile execution remains out of scope.
- Static explanation can become stale if runtime rules change. Mitigation: it reuses
  `build_external_transition_profile` and `build_governance_pack_manifest` instead of duplicating
  runtime semantics.
- Summary output hides details. Mitigation: JSON remains available with `--output json`.

---

## Migration Plan

- Add the governance-owned external profile loader.
- Refactor `external-run` to use the loader.
- Add the transition profile explanation payload and CLI.
- Register the command-plane route.
- Add tests and archive the OpenSpec change after validation.

---

## Open Questions

- Should the follow-up capability-pack profile surface use one generic profile file shape, or should
  it start from Python API over current `PipelineSpec` and compiled orchestration contracts?
