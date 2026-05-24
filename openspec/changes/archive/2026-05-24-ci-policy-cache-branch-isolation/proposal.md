# Proposal: Isolate GitLab Policy Cache By Ref

---

## Why

The latest `dev` and `master` hosted GitLab pipelines ran the same commit, but `master` policy work
waited behind `dev` because the GitLab policy job uses one global `policy-cache` resource group.
That protects policy-result cache writes, but it also serializes independent branch publication
pipelines.

This slows the skills/OpenSpec evolution loop because every remote closeout waits for duplicate
policy work even when the two refs should be able to validate in parallel.

---

## What Changes

In scope:

- Keep hosted GitLab dependency caches separate from repo-owned policy result caches.
- Keep non-policy GitLab jobs as policy-result cache readers only.
- Scope the GitLab policy-result cache key by `CI_COMMIT_REF_SLUG`.
- Scope the GitLab policy cache resource group by `CI_COMMIT_REF_SLUG` so same-ref policy writers
  still serialize, while different refs can run concurrently.
- Sync the tracked GitLab CI projection and update tests/docs.

Out of scope:

- Changing GitHub Actions cache behavior.
- Splitting the hosted test suite.
- Weakening policy proof content or skipping remote CI.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitlab-policy-cache; reuse=extend; change=scope
  policy-result cache keys and cache-write resource groups by GitLab ref slug;
  facet:lifecycle=runtime; facet:surface=cli; facet:execution=host; facet:consumer=agent;
  facet:authority=repo-local

---

## Impact

- Affected surfaces:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/ci/README.md`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `openspec/specs/proof-lane-execution/spec.md`

- Operational risk:

  - First policy run for a branch-specific cache key may be cold.
  - Same-ref policy jobs remain serialized by resource group.
  - Different refs no longer block each other on a global policy-cache lock.
