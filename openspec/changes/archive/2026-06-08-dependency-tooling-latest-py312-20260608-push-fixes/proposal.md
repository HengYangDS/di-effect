# Dependency Tooling Latest Py312 Push Fixes

## Summary

Close the strict push blockers exposed after the Python 3.12+ dependency and tooling refresh by
aligning upgraded optional dependency metadata and preserving declared check usage in command-plane
help output.

## Why

- The governance optional-dependency descriptor still referenced the pre-refresh
  `openmetadata-ingestion` floor after package metadata advanced.
- `RootIssueCheck` command-plane delegation replaced an explicitly declared usage string with the
  bare public command path, hiding option details such as `--log-json`.
- The maintainer push route must pass local pre-push checks before remote CI can validate the final
  `dev` and `master` refs.

## What Changes

- Synchronize the `openmetadata-ingestion` optional dependency fixture and policy rationale with the
  refreshed package metadata.
- Preserve a declared `RootIssueCheck.usage` value when command-plane help delegates to the package
  CLI.
- Align the terminal architecture registry/help metadata and focused tests with the bounded agent
  capsule wording and `--log-json` usage.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=dependency-tooling-push-proof-alignment; reuse=extend; change=upgraded
  optional dependency descriptors and delegated check help output must stay aligned with owner
  metadata and declared usage under strict push proof; facet:lifecycle=validation;
  facet:surface=cli,schema; facet:authority=repo-local

## Impact

- Local strict push proof no longer fails on upgraded governance dependency metadata or hidden
  terminal-contract help options.
- Runtime check behavior is unchanged except that declared check usage remains visible through the
  unified command plane.
