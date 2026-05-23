# Proposal: Harden Hosted Policy Cache Observability

---

## Why

Hosted policy jobs can report a successful cache restore while the cached policy profile still
reports `cache=0/N`. Existing logs prove the cache archive is saved after policy execution, but they
do not prove the repo-owned cache entries were present immediately before policy preflight.

The repository needs a small, durable observation point at the cache surface boundary. The fix
should not change cache keys, weaken fingerprints, or duplicate cache semantics across CI systems.

## What Changes

In scope:

- Add a diagnostics mode to the shared policy-cache surface initializer.
- Enable hosted policy-cache surface summaries for GitHub and GitLab policy lanes.
- Enable existing policy preflight cache diagnostics in hosted policy lanes.
- Prove the CI templates and projections expose the diagnostics before policy execution.

Out of scope:

- Replacing the GitLab Runner cache backend.
- Persisting heavyweight runtime caches.
- Changing policy-cache fingerprints or cache invalidation rules.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-policy-cache-observability; reuse=extend; change=hosted
  policy lanes expose cache-surface and preflight-cache diagnostics before cached policy execution;
  facet:lifecycle=validation

## Impact

- Affected code/tests:

  - `.config/ci/ensure_policy_cache_surfaces.sh`
  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/ci/github-actions.yml.template`
  - `.github/workflows/ci.yml`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - Hosted policy logs include a bounded cache summary and preflight cache diagnostic lines.
  - Cache contents and invalidation semantics are unchanged.
