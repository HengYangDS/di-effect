# Proposal: govern-script-private-access-exceptions

______________________________________________________________________

## Why

The script private-access proof gate already rejects new cross-module imports of private script
surfaces and fails stale allowlist entries, but the retained exceptions are still bare strings.

That leaves one governance gap: an allowed private-access pair can stay in policy without an owner,
without a review reason, and without an expiry that forces renewal or retirement.

______________________________________________________________________

## What Changes

In scope:

- Upgrade `script_private_access` exceptions from bare `allowed_pairs` strings to structured policy
  entries with `pair`, `owner`, `reason`, and `expires_on`.
- Add a review-window policy so near-expiry exceptions fail policy load before they silently become
  permanent.
- Keep the checker contract stable by flattening structured exceptions back to the existing pair
  set for enforcement.
- Add targeted policy-loader tests and refresh proof-baseline deltas for the stronger exception
  contract.

Out of scope:

- Changes to the private-access detection semantics themselves.
- New script private-access exceptions beyond migrating the tracked existing inventory.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=script private-access exceptions require owner, reason, and review
  expiry metadata and fail proof when stale or anonymous; facet:surface=cli,docs,schema;
  facet:consumer=human,agent

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/script_private_access.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/script_private_access_policy.py`
  - `tests/unit/di_effect_tooling/test_script_private_access_policy.py`
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing exceptions stay valid only when they carry accountable renewal metadata.
  - The checker entrypoint remains stable because enforcement still consumes flattened pair values.
