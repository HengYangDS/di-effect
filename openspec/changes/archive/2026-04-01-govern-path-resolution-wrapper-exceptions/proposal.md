# Proposal: govern-path-resolution-wrapper-exceptions

______________________________________________________________________

## Why

The path-resolution wrapper proof gate already rejects redundant passthrough wrappers and fails
stale allowlist entries, but the retained exceptions are still bare strings.

That leaves one governance gap: an allowed wrapper can stay in policy without an owner, without a
review reason, and without an expiry that forces renewal or retirement.

______________________________________________________________________

## What Changes

In scope:

- Upgrade `path_resolution_wrappers` exceptions from bare `allowed_wrappers` strings to structured
  policy entries with `wrapper`, `owner`, `reason`, and `expires_on`.
- Add a review-window policy so near-expiry exceptions fail policy load before they silently become
  permanent.
- Keep the checker contract stable by flattening structured exceptions back to the existing wrapper
  set for enforcement.
- Add targeted policy-loader tests and refresh proof-baseline deltas for the stronger exception
  contract.

Out of scope:

- Changes to the redundant-wrapper detection semantics themselves.
- New path-resolution wrapper exceptions beyond preserving the currently empty tracked inventory.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=path-resolution wrapper exceptions require owner, reason, and review
  expiry metadata and fail proof when stale or anonymous; facet:surface=cli,docs,schema;
  facet:consumer=human,agent

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/path_resolution_wrappers.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/path_resolution_wrappers_policy.py`
  - `tests/unit/di_effect_tooling/test_path_resolution_wrappers_policy.py`
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - Future exceptions stay valid only when they carry accountable renewal metadata.
  - The checker entrypoint remains stable because enforcement still consumes flattened wrapper
    values.
