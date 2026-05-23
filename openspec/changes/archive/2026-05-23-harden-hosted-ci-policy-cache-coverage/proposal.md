# Proposal: Harden Hosted CI Policy Cache Coverage

---

## Why

Hosted policy lanes run the shared cached policy profile, but the hosted cache declarations only
persisted pip/uv and a small CLI metadata subset. Remote GitLab evidence showed a successful policy
job with `cache=0/121`, so the profile contract existed locally but was not carried through the
hosted runner cache boundary.

The right fix is not to cache all of `var/cache`: local state contains heavyweight interpreter,
test, and tool-runtime directories. Hosted CI should persist only repo-owned lightweight policy
cache roots and singleton cache files.

---

## What Changes

In scope:

- Persist repo-owned lightweight policy cache roots in hosted GitLab and GitHub policy lanes.
- Persist singleton policy cache files that are small, fingerprint-backed, and governed by the
  repository.
- Initialize declared GitLab cache surfaces so first-run uploads do not create avoidable repo-owned
  cache warnings.
- Keep heavyweight or volatile runtime caches out of hosted policy cache declarations.

Out of scope:

- Caching the whole `var/cache` tree.
- Caching third-party analysis directories such as mypy, Ruff, pytest, Hypothesis, grimp, or
  import-linter state.
- Weakening policy coverage or changing the shared full-cached profile.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-ci-policy-cache-coverage; reuse=extend; change=hosted
  GitHub and GitLab policy lanes persist repo-owned lightweight policy cache roots and singleton
  cache files while excluding heavyweight runtime cache directories; facet:surface=schema;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.config/ci/github-actions.yml.template`
  - `.gitlab-ci.yml`
  - `.github/workflows/ci.yml`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`

- Interfaces, migrations, or operational risks:

  - Hosted policy cache keys stay tied to dependency locks and `pyproject.toml`.
  - Existing cache files remain in their current schema and paths.
  - First hosted runs may be cold; runs after a successful cache upload should restore substantially
    more policy cache hits.
