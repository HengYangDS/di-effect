# Enable Cached Fast Policy Profile

## Summary

Enable the shared policy cache environment for fast and local changed-scope policy lanes by adding a
dedicated `fast-cached` profile and wiring CI and pre-push commands to it.

## Why

Hosted CI now persists the repo-owned policy cache surfaces, but fast policy lanes still invoke
`di-effect policy run --mode fast` without a cache-enabled policy profile. Restored cache payloads
therefore improve bootstrap cost but do not enable policy preflight cache hits.

The same split exists in local CI and changed-scope pre-push policy commands: full policy uses the
shared cached profile, while fast/local changed-scope policy does not.

## What Changes

- Add a repository-owned `fast-cached` policy profile for changed-scope policy runs with runtime
  caches enabled.
- Route hosted GitHub and GitLab fast policy invocations through `--profile fast-cached`.
- Route local fast CI and changed-scope pre-push policy commands through the same profile.
- Keep `full-cached` as the full-scope publication profile.

## Non-Goals

- Changing full-policy coverage or replacing `full-cached`.
- Persisting heavyweight third-party runtime cache directories.
- Adding compatibility aliases or duplicate profile names.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=cached-fast-policy-profile; reuse=extend; change=fast and local
  changed-scope policy lanes share one cached fast profile while preserving changed-scope semantics;
  facet:lifecycle=runtime,validation; facet:surface=cli,schema

## Impact

- GitHub and GitLab workflow templates and generated workflow files.
- Local CI pipeline command planning.
- Changed-scope pre-push policy command planning.
- Policy profile package data and focused regression coverage.
