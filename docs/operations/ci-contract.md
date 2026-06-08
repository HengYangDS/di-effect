# CI Contract

- **Status**: Active
- **Last Updated**: 2026-05-12
- **Reference map**: [Docs Index](../README.md)

## Goal

Keep one CI behavior contract that works in three modes:

1. Local-only (no hosted CI files committed)
1. GitHub enabled
1. GitLab enabled

The contract requires the same quality gates and outputs in all modes.

Execution steps and pass criteria are captured in [CI Execution Checklist](ci-checklist.md).

---

## Canonical Entrypoints

- Local full gate: `di-effect ci pipeline --mode full`
- Local fast gate: `di-effect ci pipeline --mode fast`
- Local strict gate:
  `di-effect ci pipeline --mode full --check-hosted-templates --hosted-templates-require-present`
- Local emulators: `di-effect ci emulation --mode both`, `di-effect ci act`,
  `di-effect ci gitlab-local`
- Implementation entrypoints:
  `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py`
  ([implementation][implementation-pipeline-control-implementation]),
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/act.py`][implementation-act-implementation],
  and `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py`
  ([implementation][implementation-gitlab-local-implementation])
- Docker gate compose/project defaults are resolved from
  `packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py`
  ([implementation][implementation-defaults-implementation]).

Hosted template sync:

- Canonical public entrypoint: `di-effect ci templates sync`
- Generate GitHub CI: `di-effect ci templates sync --target github --force`
- Generate GitLab CI: `di-effect ci templates sync --target gitlab --force`
- Check template drift: `di-effect ci templates sync --target github,gitlab --check`
- Check drift + require generated files:
  `di-effect ci templates sync --target github,gitlab --check --require-present`

---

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

---

## Hosted CI Policy

- Source of truth is always the templates documented in
  [`.config/ci/README.md`](../../.config/ci/README.md) (`.config/ci/*.template`; primary templates:
  [`.config/ci/templates/hosted/github-actions.yml`][config-github-actions-config] and
  [`.config/ci/templates/hosted/gitlab-ci.yml`][config-gitlab-ci-config]).
- Generated hosted files are derived artifacts.
- Generated vs tracked is decided by governance role, not by generation mechanism alone: reviewable
  repo projections stay tracked, while local helper/runtime materialization stays ignored.
- Do not hand-edit generated hosted CI files.
- Template changes must be followed by sync and drift check.
- The hosted gitleaks lane invokes the pre-commit `gitleaks` hook with
  `--pre-commit-config .pre-commit-config.yaml --hook-stage manual` before the binary range scan.
  Keep the hook in `.pre-commit-config.yaml` `stages: [manual]` whenever CI templates, generated
  hosted files, or `di-effect repo check quality gitleaks` change.
- Tracked-under-ignored is a contract violation. If a path is reviewable repo contract, remove the
  ignore rule; if it is local state, remove it from the index with `git rm --cached -- <path>`.

Current tracked hosted mode:

- [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) and
  [`.gitlab-ci.yml`](../../.gitlab-ci.yml) are tracked generated projections.
- [`.gitignore`](../../.gitignore) does not ignore hosted CI files.
- Refresh hosted CI files from templates with
  `di-effect ci templates sync --target github,gitlab --force`.
- Strict drift checks should enforce generated file presence with
  `di-effect ci templates sync --target github,gitlab --check --require-present`.

If you intentionally fall back to local-only mode:

1. Reintroduce ignore rules for hosted files.
1. Remove the tracked hosted CI files from the index.
1. Use template drift checks without `--require-present`.

---

## Activation Playbooks

### GitHub Activation

1. Generate [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) from
   [`.config/ci/templates/hosted/github-actions.yml`][config-github-actions-config].
1. Configure required repository secrets/variables.
1. Run local strict gate.
1. Open PR with generated workflow and template changes (if any).

### GitLab Activation

1. Generate [`.gitlab-ci.yml`](../../.gitlab-ci.yml) from
   [`.config/ci/templates/hosted/gitlab-ci.yml`][config-gitlab-ci-config].
1. Configure required project CI variables/tokens.
1. Run local strict gate.
1. Open MR with generated pipeline and template changes (if any).

### Dual-Platform Activation

1. Generate both hosted files.
1. Run strict template checks.
1. Verify both platforms use the same quality thresholds.
1. Compare artifacts and failure semantics weekly until stable.

---

## Governance Rules

- Prefer local gate as baseline before any hosted pipeline execution.
- Keep naming and stage intent consistent across GitHub and GitLab templates.
- Any new gate must land first in local pipeline, then templates.
- Changes to CI behavior require updating this document and runbook references.

---

## Roadmap

1. Phase 1 (now): local gate + template sync are baseline.
1. Phase 2: strict mode required for release branches.
1. Phase 3: enable one hosted platform as primary.
1. Phase 4: optional dual-platform parallel run with parity checks.
1. Phase 5: periodic drift audits and test hardening.

[config-github-actions-config]: ../../.config/ci/templates/hosted/github-actions.yml
[config-gitlab-ci-config]: ../../.config/ci/templates/hosted/gitlab-ci.yml
[implementation-act-implementation]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/act.py
[implementation-defaults-implementation]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py
[implementation-gitlab-local-implementation]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py
[implementation-pipeline-control-implementation]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py
