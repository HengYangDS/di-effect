# Proposal: Split GitLab Dependency And Policy Caches

---

## Why

Remote GitLab evidence on 2026-05-23 showed hosted jobs restoring the shared cache while still
downloading the Python dependency set in each job. The cache declaration mixed pip/uv dependency
downloads with repo-owned policy result surfaces, but only the policy job wrote the combined cache
back. That shape is not MECE: third-party dependency download state and repository proof results
have different writers, invalidation semantics, and operational risks.

Hosted GitLab should let normal jobs warm dependency downloads without letting them overwrite policy
result evidence.

## What Changes

In scope:

- Split hosted GitLab cache declarations into `dependency-cache` and `policy-result-cache`.
- Allow hosted jobs to pull-push the dependency cache for `var/cache/pip` and `var/cache/uv`.
- Keep repo-owned policy result cache paths single-writer under the policy job and `policy-cache`
  resource group.
- Update tests, CI docs, generated GitLab projection, and proof-lane spec.

Out of scope:

- Changing GitHub cache behavior.
- Replacing the runner image.
- Weakening policy cache diagnostics or policy result cache single-writer governance.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitlab-cache-boundaries; reuse=refine; change=hosted GitLab
  separates dependency download caches from repo-owned policy result caches so dependency bootstrap
  can warm independently while policy results remain single-writer; facet:lifecycle=validation

## Impact

- Affected paths:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/ci/README.md`
  - `openspec/specs/proof-lane-execution/spec.md`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`

- Operational risks:

  - GitLab jobs may race to update dependency cache archives, but the dependency cache is fungible
    download state.
  - Policy result cache paths remain protected by the existing single-writer resource group.
