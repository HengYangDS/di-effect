# CI Contract

- **Status**: Active
- **Last Updated**: 2026-03-23
- **Reference map**: [Docs Index](../README.md)

## Goal

Keep one CI behavior contract that works in three modes:

1. Local-only (no hosted CI files committed)
1. GitHub enabled
1. GitLab enabled

The contract requires the same quality gates and outputs in all modes.

Execution steps and pass criteria are captured in [CI Execution Checklist](ci-checklist.md).

______________________________________________________________________

## Canonical Entrypoints

- Preferred local gate aliases: `just ci`, `just ci-fast`, `just ci-strict`

- Preferred local emulator aliases: `just act`, `just gitlab-ci-local`

- Implementation entrypoints:
  [`scripts/run/run_ci_pipeline.py`](../../scripts/run/run_ci_pipeline.py),
  [`scripts/run/run_act.py`](../../scripts/run/run_act.py), and
  [`scripts/run/run_gitlab_ci_local.py`](../../scripts/run/run_gitlab_ci_local.py)

- Raw module entrypoints when task-runner aliases are unavailable:

  - Local full gate: `python -m scripts.run.run_ci_pipeline --mode full`
  - Local fast gate: `python -m scripts.run.run_ci_pipeline --mode fast`
  - Local strict gate (hosted files must exist and match templates):
    `python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present`
  - GitHub Actions: `python -m scripts.run.run_act`

- GitLab CI: `python -m scripts.run.run_gitlab_ci_local`

- Docker gate compose/project defaults are resolved by [`justfile`](../../justfile) from
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py).

Hosted template sync:

- Source implementation:
  [`scripts/sync/sync_ci_templates.py`](../../scripts/sync/sync_ci_templates.py)
- Generate GitHub CI: `python -m scripts.sync.sync_ci_templates --target github --force`
- Generate GitLab CI: `python -m scripts.sync.sync_ci_templates --target gitlab --force`
- Check template drift:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`
- Check drift + require generated files:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`

______________________________________________________________________

## Required Gates

Every mode must preserve these gates:

- Pre-commit checks
- Policy checks
- Test checks
- Artifact/report paths stay under `var/`

Default output paths:

- Tests: `var/reports/tests/`
- Compliance: `var/reports/compliance/`
- Gitleaks: `var/reports/gitleaks/`

______________________________________________________________________

## Hosted CI Policy

- Source of truth is always the templates documented in
  [`.config/ci/README.md`](../../.config/ci/README.md)
  (`.config/ci/*.template`; primary templates:
  [`.config/ci/github-actions.yml.template`](../../.config/ci/github-actions.yml.template) and
  [`.config/ci/gitlab-ci.yml.template`](../../.config/ci/gitlab-ci.yml.template)).
- Generated hosted files are derived artifacts.
- Do not hand-edit generated hosted CI files.
- Template changes must be followed by sync and drift check.

Current local-only default:

- [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) and
  [`.gitlab-ci.yml`](../../.gitlab-ci.yml) are ignored in
  [`.gitignore`](../../.gitignore).
- They can be generated locally on demand.

If you move to tracked hosted CI mode later:

1. Remove ignore rules for hosted files.
1. Generate files from templates.
1. Enforce `--require-present` checks in CI/local strict mode.

______________________________________________________________________

## Activation Playbooks

### GitHub Activation

1. Generate [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) from
   [`.config/ci/github-actions.yml.template`](../../.config/ci/github-actions.yml.template).
1. Configure required repository secrets/variables.
1. Run local strict gate.
1. Open PR with generated workflow and template changes (if any).

### GitLab Activation

1. Generate [`.gitlab-ci.yml`](../../.gitlab-ci.yml) from
   [`.config/ci/gitlab-ci.yml.template`](../../.config/ci/gitlab-ci.yml.template).
1. Configure required project CI variables/tokens.
1. Run local strict gate.
1. Open MR with generated pipeline and template changes (if any).

### Dual-Platform Activation

1. Generate both hosted files.
1. Run strict template checks.
1. Verify both platforms use the same quality thresholds.
1. Compare artifacts and failure semantics weekly until stable.

______________________________________________________________________

## Governance Rules

- Prefer local gate as baseline before any hosted pipeline execution.
- Keep naming and stage intent consistent across GitHub and GitLab templates.
- Any new gate must land first in local pipeline, then templates.
- Changes to CI behavior require updating this document and runbook references.

______________________________________________________________________

## Roadmap

1. Phase 1 (now): local gate + template sync are baseline.
1. Phase 2: strict mode required for release branches.
1. Phase 3: enable one hosted platform as primary.
1. Phase 4: optional dual-platform parallel run with parity checks.
1. Phase 5: periodic drift audits and test hardening.
