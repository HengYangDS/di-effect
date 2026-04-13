# Proposal: Broaden hosted CI validation

______________________________________________________________________

## Why

The repository already validates GitLab CI definitions through
`scripts.maintenance.gitlab_ci_validation`, but the local CI pipeline still treated hosted CI
validation as a GitLab-only concern. That left GitHub workflow validation outside the shared
hosted-CI stage even though the repository already treats hosted CI templates and hosted CI
drift as first-class governance surfaces.

The local proof lane should validate hosted CI definitions as one coherent provider set, not
as one GitLab-only special case.

______________________________________________________________________

## What Changes

In scope:

- add a shared `scripts.maintenance.hosted_ci_validation` entrypoint that validates GitHub
  workflows with `actionlint` and GitLab pipelines with `glab ci lint`
- keep `scripts.maintenance.gitlab_ci_validation` as the GitLab-focused leaf helper while
  aligning it with the standard config-aware Typer entrypoint contract
- promote the local CI pipeline stage from `gitlab_ci_lint` to `hosted_ci_lint`
- preserve the legacy `--skip-gitlab-ci-lint` CLI flag as a compatibility alias while
  standardizing the new stage and option naming around hosted CI
- register the new shared hosted-CI validator in a canonical external quality tool catalog
  reused by advisory audits and quality inventory generation
- keep `glab ci lint` as the primary GitLab hosted validator while retaining
  `gitlab-ci-local` only as a local fallback surface
- preserve direct `python scripts/...` execution for hosted-CI-adjacent entrypoints that
  import repo-local `scripts.*` modules
- add regression coverage for provider selection, skip behavior, pipeline stage wiring,
  external quality catalog reuse, and direct script entrypoint bootstrap ordering

Out of scope:

- changing hosted CI template generation itself
- replacing GitLab-specific validation helpers used by other scripts
- changing the proof ordering of later `pre_commit`, policy, or test stages

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=local CI pipeline execution may validate GitHub and GitLab
  hosted CI definitions through one shared hosted-CI stage while preserving
  GitLab-specific helper reuse and backward-compatible skip flags;
  facet:lifecycle=validation,runtime;
  facet:surface=cli; facet:execution=host,container; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/maintenance/hosted_ci_validation.py`
  - `scripts/maintenance/gitlab_ci_validation.py`
  - `scripts/maintenance/external_quality_tools.py`
  - `scripts/generate/generate_quality_tool_inventory.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_common.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_lint_configs.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_script_coverage.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_tool_stacks.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_markdown.py`
  - `scripts/run/run_quality_advisory_audits.py`
  - `scripts/run/run_ci_pipeline.py`
  - `tests/unit/scripts/test_hosted_ci_validation.py`
  - `tests/unit/scripts/test_gitlab_ci_validation.py`
  - `tests/unit/scripts/test_run_ci_pipeline.py`
  - `tests/unit/scripts/test_external_quality_tools.py`
  - `tests/unit/scripts/test_generate_quality_tool_inventory.py`
  - `tests/unit/scripts/test_run_quality_advisory_audits.py`
  - `tests/unit/scripts/test_script_entrypoint_bootstrap.py`
  - `openspec/changes/broaden-hosted-ci-validation/`

- Interfaces, migrations, or operational risks:

  - `--skip-gitlab-ci-lint` remains accepted as a compatibility alias.
  - The new hosted-CI stage broadens validation scope but keeps the same downstream gate
    ordering.
