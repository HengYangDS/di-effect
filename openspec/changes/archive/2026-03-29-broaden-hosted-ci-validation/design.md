# Design: Broaden hosted CI validation

______________________________________________________________________

## Context

The repository already has three relevant truth surfaces:

- template sync and consistency checks treat hosted CI files as a governed surface
- `actionlint` is already a tracked external quality tool for GitHub workflow definitions
- `gitlab_ci_validation` already provides reusable GitLab pipeline validation helpers
- advisory audits and quality inventory generation both need one canonical source of truth for
  mature external tool metadata and discovered targets

What was missing was one coherent orchestration layer that let `run_ci_pipeline` validate
hosted CI as a single concern instead of a GitLab-only stage.

The invariant remains unchanged: hosted CI validation should stay thin, composable, and
backward compatible where existing callers depend on GitLab-focused helpers.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- unify hosted CI validation under one shared CLI surface
- keep provider-specific logic high-cohesion in leaf helpers rather than bloating the local
  CI pipeline entrypoint
- preserve backward compatibility for GitLab-only callers and skip flags
- align the GitLab validator entrypoint with the repo-standard config-aware Typer contract
- share external quality tool metadata across advisory and inventory surfaces rather than
  duplicating tool-specific planning logic
- keep direct script execution stable when entrypoints depend on repo-local `scripts.*`
  imports

**Non-Goals:**

- replacing provider-specific helpers with one monolithic validator implementation
- changing template sync policy or hosted CI governance documents
- changing the order or required/optional semantics of unrelated CI pipeline stages

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `scripts.run.run_ci_pipeline`
  - `scripts.maintenance.hosted_ci_validation`
  - `scripts.maintenance.gitlab_ci_validation`
  - `scripts.maintenance.external_quality_tools`
  - `scripts.generate.generate_quality_tool_inventory`
  - `scripts.run.run_quality_advisory_audits`

- Rejected parallel workflow:

  - embedding GitHub and GitLab validation command construction directly in
    `run_ci_pipeline`, because that would thicken the orchestration entrypoint and fragment
    validation reuse

______________________________________________________________________

## Decisions

- Decision: hosted CI validation gets its own shared entrypoint.

  - Rationale: `run_ci_pipeline` should orchestrate stages, not own provider-specific
    validation details.

- Decision: GitLab validation remains a focused reusable helper.

  - Rationale: other scripts already depend on GitLab-specific helper names and command
    builders.

- Decision: the pipeline stage name moves to `hosted_ci_lint`.

  - Rationale: the stage now validates multiple hosted-CI providers, so the old GitLab-only
    label becomes misleading.

- Decision: keep `--skip-gitlab-ci-lint` as an alias for `--skip-hosted-ci-lint`.

  - Rationale: compatibility matters for operators and scripts that already use the old
    option.

- Decision: align `gitlab_ci_validation` with the shared CLI wrapper used at that time.

  - Rationale: repo CLI entrypoints should follow one Typer/config contract rather than
    leaving one validator surface as a CLI outlier.

- Decision: advisory audits and inventory generation share one canonical external quality tool
  catalog.

  - Rationale: the repo should not maintain parallel tool metadata, target discovery, and
    skip semantics for the same mature external tools.

- Decision: `glab ci lint` remains the primary GitLab hosted validator, and
  `gitlab-ci-local` remains a local fallback only.

  - Rationale: hosted validation should prefer provider-native semantics, while local
    emulation stays explicitly secondary.

- Decision: entrypoints that import repo-local `scripts.*` modules bootstrap before those
  imports.

  - Rationale: direct `python scripts/...` execution must remain valid outside package-style
    import contexts.

______________________________________________________________________

## Risks / Trade-offs

- Risk: broadening the stage could surprise operators who expected GitLab-only validation.

  - Mitigation: rename the stage and option to `hosted_ci_*` while keeping the legacy skip
    alias.

- Risk: the new shared validator could duplicate provider logic.

  - Mitigation: keep GitLab-specific execution in `gitlab_ci_validation` and use existing
    external quality target discovery for GitHub workflows.

- Risk: inventory and tool metadata could drift from real entrypoints.

  - Mitigation: register the shared hosted-CI validator in the external quality tool
    entrypoint map.

- Risk: advisory planning and inventory rendering could fork into separate per-tool code
  paths.

  - Mitigation: drive both from the same canonical external tool catalog with declarative
    advisory metadata.

- Risk: direct script execution could break if repo-local `scripts.*` imports occur before
  bootstrap.

  - Mitigation: move repo-local script imports behind `bootstrap_script(...)` and add
    regression coverage for `--help` entrypoint execution.

______________________________________________________________________

## Migration Plan

- add `scripts.maintenance.hosted_ci_validation`
- align `scripts.maintenance.gitlab_ci_validation` with the standard config-aware Typer
  contract
- rewire `scripts.run.run_ci_pipeline` to use one hosted-CI stage and compatibility alias
- consolidate external quality tool metadata for advisory and inventory surfaces
- validate with targeted Ruff, direct script entrypoint checks, and CI-related unit tests

______________________________________________________________________

## Open Questions

- Should a later round parallelize GitHub and GitLab provider validation inside the shared
  hosted-CI stage when local CI wall time makes that worthwhile?
