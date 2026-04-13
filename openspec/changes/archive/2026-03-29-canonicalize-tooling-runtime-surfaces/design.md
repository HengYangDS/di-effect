# Design: Canonicalize tooling runtime surfaces

______________________________________________________________________

## Context

The repository already expects scripts to behave as thin entrypoints, but several proof and
runtime surfaces were still treating `scripts.*` modules as reusable libraries. That created two
structural problems:

- orchestration scripts owned shared behavior instead of delegating to package canonical surfaces
- proof, advisory, and readiness flows reused script-private helpers, which made ownership and
  static boundaries harder to reason about

The affected behaviors are not one-off CLIs. They are shared runtime and proof concerns reused by
multiple entrypoints:

- Docker autonomy runtime lifecycle and readiness checks
- GitLab validation backend availability and command construction
- external quality tool target discovery and advisory planning
- quality tooling inventory coverage, rendering, and generated output

These concerns belong in `di_effect_tooling.repo`, where host and container flows can share one
canonical implementation surface.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- make scripts orchestration-only and keep reusable logic package-owned
- remove script-to-script library coupling for the touched runtime and proof surfaces
- preserve the repo-standard Typer CLI contract for touched entrypoints
- keep direct `python scripts/...` execution stable through correct bootstrap ordering
- reuse one canonical catalog and coverage runtime across advisory and inventory proof surfaces

**Non-Goals:**

- introducing compatibility shims or re-export layers to preserve old script helper imports
- redesigning unrelated proof lanes or repository-wide documentation governance
- changing hosted CI provider policy beyond canonicalizing the shared runtime helpers

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `di_effect_tooling.repo.autonomy_runtime_docker*`
  - `di_effect_tooling.repo.gitlab_ci_validation_runtime`
  - `di_effect_tooling.repo.external_quality_tool_*`
  - `di_effect_tooling.repo.quality_tool_inventory_*`
  - thin Typer entrypoints under `scripts/maintenance/`, `scripts/run/`, and `scripts/generate/`

- Rejected parallel workflow:

  - keeping shared runtime and proof logic inside `scripts.*` modules and importing those scripts
    as library surfaces from other scripts

______________________________________________________________________

## Decisions

- Decision: reusable runtime and proof logic moves into `di_effect_tooling.repo`.

  - Rationale: package-owned modules are the canonical surface for shared behavior; scripts are not.

- Decision: touched script entrypoints stay on Typer and delegate inward.

  - Rationale: CLI consistency and thin entrypoint ownership matter more than preserving old helper
    placement.

- Decision: obsolete script-local helper modules are deleted rather than wrapped with shims.

  - Rationale: no-shim migration keeps ownership explicit and prevents dual truth.

- Decision: Docker autonomy runtime orchestration and lower-level service/readiness helpers are
  separated into dedicated package modules.

  - Rationale: lifecycle orchestration and service-status primitives are distinct concerns.

- Decision: GitLab validation readiness, external quality catalog discovery, advisory planning, and
  quality inventory generation share canonical package surfaces.

  - Rationale: the same tool metadata and readiness semantics should not be duplicated across proof
    entrypoints.

- Decision: direct `python scripts/...` execution remains supported.

  - Rationale: operators still rely on direct script execution even when reusable logic has moved
    into packages.

______________________________________________________________________

## Risks / Trade-offs

- Risk: moving logic into packages could still create oversized package modules.

  - Mitigation: keep runtime/service/catalog/inventory concerns separated by owner and continue
    splitting large modules when a single owner becomes too broad.

- Risk: deleting script-local helper modules could break hidden callers.

  - Mitigation: update all tracked callers in the same change and enforce the new boundary with
    targeted checks and tests.

- Risk: direct script execution could break if bootstrap ordering regresses.

  - Mitigation: keep bootstrap ahead of repo-local imports and retain entrypoint regression tests.

- Risk: proof inventory output could drift while helper ownership changes.

  - Mitigation: regenerate the generated artifact and validate the inventory check in the same
    change.

______________________________________________________________________

## Migration Plan

- add canonical package modules for Docker runtime, GitLab validation runtime, external quality
  tool governance, and quality inventory helpers
- update touched script entrypoints to delegate to those canonical surfaces
- delete obsolete script-local helper modules instead of preserving compatibility wrappers
- validate with targeted lint, layout, proof, and unit-test coverage before commit and push

______________________________________________________________________

## Open Questions

- Which of the newly created package modules should be split further to satisfy stricter hard line
  limits without reintroducing duplication or wrapper indirection?
