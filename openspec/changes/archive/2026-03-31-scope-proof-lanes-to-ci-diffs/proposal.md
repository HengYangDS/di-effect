# Proposal: Scope proof lanes to CI diffs

## Why

The hosted `precommit` proof lane still runs the fast pre-commit surface against the whole
repository, and the raw `gitleaks` binary still scans the whole checkout. That makes hosted proof
results depend on unrelated repository debt outside the current pull request or merge request diff.

The repository already scopes hosted documentation proof to the CI diff and already resolves
provider base/head refs in policy lanes. The same diff boundary should govern hook-backed
pre-commit proof and raw gitleaks scans.

---

## What Changes

In scope:

- scope hosted `precommit` jobs to the resolved CI diff by generating a changed-files manifest and
  calling the scoped fast pre-commit entrypoint
- scope hosted raw `gitleaks` binary scans to the resolved CI commit range, with a current-commit
  fallback when no base ref is available
- update CI template consistency policy and regression coverage to require the scoped proof-lane
  tokens

Out of scope:

- changing the hosted OpenSpec MCP smoke bootstrap path
- changing repository-local hook behavior outside hosted CI proof lanes

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted precommit and raw gitleaks proof lanes MUST resolve CI
  base/head refs and stay within the changed diff instead of scanning the whole repository;
  facet:lifecycle=validation,runtime; facet:surface=ci; facet:consumer=agent,hybrid;
  facet:authority=repo-local

---

## Impact

- [`.config/ci/github-actions.yml.template`](../../../../.config/ci/github-actions.yml.template)
- [`.config/ci/gitlab-ci.yml.template`](../../../../.config/ci/gitlab-ci.yml.template)
- [`.github/workflows/ci.yml`](../../../../.github/workflows/ci.yml)
- [`.gitlab-ci.yml`](../../../../.gitlab-ci.yml)
- [`.config/tooling/repo/ci_template_consistency.toml`](../../../../.config/tooling/repo/ci_template_consistency.toml)
- [`tests/unit/scripts/test_check_ci_template_consistency.py`](../../../../tests/unit/scripts/test_check_ci_template_consistency.py)
