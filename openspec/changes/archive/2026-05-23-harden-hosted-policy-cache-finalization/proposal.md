# Harden Hosted Policy Cache Finalization

## Summary

Keep hosted policy cache surface initialization single-sourced and run it both after cache restore
and immediately before hosted cache save, while keeping repo-owned policy cache fingerprints
portable across fresh hosted checkouts.

## Why

GitLab restored the hosted policy cache and the `fast-cached` profile was active, but retried hosted
policy jobs still reported zero policy preflight cache hits. The job trace showed most singleton
cache files were missing at cache-save time, so GitLab saved only a partial cache payload. After
surface finalization was fixed, restored cache entries still missed when repo-owned fingerprints
encoded checkout-local paths or fresh checkout mtimes.

## What Changes

- Add `.config/ci/ensure_policy_cache_surfaces.sh` as the shared hosted cache surface initializer.
- Call the initializer from GitLab and GitHub after cache restore.
- Call the same initializer from hosted policy finalization paths before cache save/upload.
- Keep hosted GitLab policy cache writes single-owned by the `policy` job while non-policy jobs
  restore the cache read-only.
- Make repo-owned policy cache keys and fingerprints checkout-neutral by using repository-relative
  path labels and content-based invalidation for persistent preflight cache surfaces.
- Update focused CI template tests to verify the shared initializer, finalization calls, and
  formatter-stable keep-file assertions; add focused worktree-neutral fingerprint tests.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-policy-cache-finalization; reuse=extend; change=hosted
  policy cache surfaces are re-materialized before hosted cache save/upload so declared singleton
  cache paths cannot disappear during the job, and repo-owned cache-hit predicates no longer depend
  on checkout absolute paths or mtimes; facet:lifecycle=runtime,validation; facet:surface=cli,schema

## Impact

- Hosted GitLab and GitHub policy cache initialization becomes script-owned instead of duplicated
  inline shell.
- Hosted policy cache saves retain declared singleton policy cache files even when checks leave
  empty or untouched cache payloads.
- Hosted policy cache retries can reuse restored repo-owned cache entries across fresh checkout
  directories when governed content is unchanged.
