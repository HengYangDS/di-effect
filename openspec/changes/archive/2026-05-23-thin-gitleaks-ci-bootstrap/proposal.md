# Proposal: Thin Gitleaks CI Bootstrap

---

## Why

Remote pipeline evidence from 2026-05-24 showed the optimized `gitleaks` scan itself completed in
128 ms, while each hosted `gitleaks` job spent about 267-268 seconds on shared CI bootstrap,
dependency installation, and cache handling.

The hosted secret-scan lane should prove secrets, not prewarm the full Python development toolchain.
Ordinary push and merge-request pipelines need the direct commit-range gitleaks binary scan;
scheduled pipelines are the only path that needs pre-commit for the full-repository scan.

---

## What Changes

In scope:

- Stop GitLab `gitleaks` from inheriting global dev-toolchain `before_script`, `after_script`, and
  dependency/policy caches.
- Reuse the GitLab git-checkout repair logic through one YAML anchor.
- Install Python/pre-commit in GitHub and GitLab `gitleaks` only for scheduled full scans.
- Select the gitleaks release artifact by runner architecture.
- Keep direct commit-range gitleaks binary scans blocking for ordinary hosted CI.

Out of scope:

- Replacing the policy, precommit, docs, tests, or portability jobs.
- Introducing a custom CI image in this change.
- Changing the gitleaks version.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=hosted-secret-scan-proof; reuse=extend; change=hosted `gitleaks` avoids
  full dev-toolchain bootstrap on ordinary CI and keeps scheduled full-scan support;
  facet:lifecycle=validation; facet:surface=ci
- `proof-lane-execution`: subject=hosted-gitleaks-pre-commit-contract; reuse=refine;
  change=scheduled hosted full scans may use the native `pre-commit run gitleaks` command while
  preserving the full-config manual-stage hook contract; facet:lifecycle=validation;
  facet:surface=ci

---

## Impact

- Affected code/tests:

  - `.config/ci/github-actions.yml.template`
  - `.config/ci/gitlab-ci.yml.template`
  - `.github/workflows/ci.yml`
  - `.gitlab-ci.yml`
  - `.config/tooling/repo/ci_template_consistency.toml`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `tests/unit/di_effect_tooling/lint/cli/test_gitleaks_local.py`

- Interfaces, migrations, or operational risks:

  - Ordinary hosted `gitleaks` uses a thinner runtime path and still blocks changed commit-range
    leaks.
  - Scheduled hosted `gitleaks` installs pre-commit just in time for full-repository pre-commit
    coverage.
  - GitLab `gitleaks` no longer writes dependency or policy caches, reducing cache contention.
