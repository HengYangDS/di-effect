# Proposal: Speed Up CI Gitleaks Scope

---

## Why

Before this change, hosted CI ran a full-repository pre-commit gitleaks scan and then ran a
commit-range gitleaks binary scan in the same `gitleaks` job. For ordinary push and merge-request
verification, the commit-range scan is the blocking proof for newly introduced secrets, while the
full-repository scan repeats expensive historical coverage on every pipeline.

The CI closeout evidence shows `gitleaks` is one of the slower always-on jobs. Moving full-repo
secret scanning to scheduled pipelines keeps broad historical detection while reducing routine CI
tail latency.

---

## What Changes

In scope:

- Keep commit-range gitleaks binary scans blocking for push and merge-request CI.
- Run full-repository pre-commit gitleaks only in scheduled CI.
- Move stable policy-registry false positives from line-sensitive fingerprints into shared gitleaks
  configuration.
- Update GitHub Actions and GitLab CI source templates, projections, and tests.

Out of scope:

- Replacing gitleaks with another secret-scanning tool.
- Changing policy, test, docs, or portability job selection.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=hosted-secret-scan-proof; reuse=extend; change=hosted CI distinguishes
  ordinary commit-range secret scans from scheduled full-repository secret scans;
  facet:lifecycle=validation; facet:surface=ci

---

## Impact

- Affected code/tests:

  - `.config/ci/github-actions.yml.template`
  - `.config/ci/gitlab-ci.yml.template`
  - `.gitleaks.toml`
  - `.gitleaksignore`
  - `.pre-commit-config.yaml`
  - `.github/workflows/ci.yml`
  - `.gitlab-ci.yml`
  - `.config/tooling/repo/skill_activation_contracts.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/lint/cli/gitleaks_local.py`
  - `tests/unit/di_effect_tooling/lint/cli/test_gitleaks_local.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`

- Interfaces, migrations, or operational risks:

  - Ordinary CI still blocks on changed commit-range leaks.
  - Full historical repository scan moves to schedule cadence.
  - Policy registry schema-key false positives use path and line-pattern allowlisting instead of
    commit-fingerprint suppressions.
