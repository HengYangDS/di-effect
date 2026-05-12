# Proposal: Fix Hosted Gitleaks Stage Contract

---

## Why

Hosted GitLab CI failed in the `gitleaks` policy job because the job invoked
`di-effect repo pre-commit run --hook gitleaks --hook-stage manual` without selecting the full
pre-commit config. The command-plane default is the fast config, which does not own the gitleaks
hook, so hosted CI could not find the hook even though the canonical full config contains it.

The same contract was duplicated across GitLab, GitHub, and the local gitleaks command surface
without a test binding config selection, hook stage, and generated hosted projections together.

---

## What Changes

In scope:

- Make hosted GitLab and GitHub gitleaks pre-commit invocations select `.pre-commit-config.yaml`
  explicitly.
- Mark the full-config gitleaks hook as a `manual` stage hook.
- Align `di-effect repo check quality gitleaks` with the same full-config/manual-stage pre-commit
  contract and add a `--skip-binary` proof mode for pre-commit-only validation.
- Add tests that bind hosted projections, templates, local CLI command construction, and
  `.pre-commit-config.yaml` stage metadata together.
- Update CI drift guidance and closeout ordering for template projection and DocOS artifact checks.

Out of scope:

- Changing the hosted binary gitleaks range-scan semantics.
- Rotating or adjudicating existing historical gitleaks findings.
- Replacing the fast pre-commit config default for ordinary local pre-commit usage.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitleaks-stage-contract; reuse=extend; change=hosted
  gitleaks proof lanes must bind full pre-commit config selection, manual hook stage, generated
  hosted projections, and local command-plane validation; facet:surface=cli,docs

---

## Impact

- Affected code/tests:

  - `.pre-commit-config.yaml`
  - `.config/ci/gitlab-ci.yml.template`
  - `.config/ci/github-actions.yml.template`
  - `.gitlab-ci.yml`
  - `.github/workflows/ci.yml`
  - `packages/di-effect-tooling/src/di_effect_tooling/lint/cli/gitleaks_local.py`
  - `tests/unit/di_effect_tooling/lint/cli/test_gitleaks_local.py`

- Interfaces, migrations, or operational risks:

  - Hosted CI gitleaks keeps its existing binary delta scan, but the pre-commit hook now uses the
    full config explicitly.
  - Local `di-effect repo check quality gitleaks --skip-binary` can prove the pre-commit
    config/stage contract without failing on local historical binary-scan baseline findings.
