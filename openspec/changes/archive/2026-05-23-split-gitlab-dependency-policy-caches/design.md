# Design: GitLab Cache Boundary Split

---

## Boundary

The hosted GitLab cache contract has two authorities:

- dependency downloads: `var/cache/pip`, `var/cache/uv`
- repo-owned policy results: docs, quality, repo, and singleton fingerprint cache files

These authorities should not share one cache key or write policy. Dependency cache is fungible and
safe for normal jobs to update after bootstrap. Policy result cache is evidence-bearing repository
state and stays single-writer through the policy job.

## Decisions

- Introduce a `dependency-cache` anchor keyed by the dev lock and root `pyproject.toml`, containing
  only pip and uv cache paths.
- Introduce a `policy-result-cache` anchor keyed by the same source inputs, containing only
  repo-owned policy result paths.
- Configure default hosted GitLab jobs to `pull-push` dependency cache and `pull` policy result
  cache.
- Configure the policy job to `pull-push` both caches, preserving the existing `policy-cache`
  resource group for policy result writeback serialization.

## Invariants

- No normal hosted GitLab job writes repo-owned policy result cache paths.
- Dependency cache paths do not appear in the policy result cache path set.
- Policy result cache paths do not appear in the dependency cache path set.
- The generated `.gitlab-ci.yml` projection stays synchronized with the template.
