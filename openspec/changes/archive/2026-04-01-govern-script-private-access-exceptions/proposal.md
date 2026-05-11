# Proposal: govern-execution-surface-private-access-exceptions

---

## Why

The execution-surface private-access proof gate already rejects new cross-module imports of private
script surfaces and fails stale allowlist entries, but the retained exceptions are still bare
strings.

That leaves one governance gap: an allowed private-access pair can stay in policy without an owner,
without a review reason, and without an expiry that forces renewal or retirement.

---

## What Changes

In scope:

- Upgrade `execution_surface_private_access` exceptions from bare `allowed_pairs` strings to
  structured policy entries with `pair`, `owner`, `reason`, and `expires_on`.
- Add a review-window policy so near-expiry exceptions fail policy load before they silently become
  permanent.
- Keep the checker contract stable by flattening structured exceptions back to the existing pair set
  for enforcement.
- Add targeted policy-loader tests and refresh proof-baseline deltas for the stronger exception
  contract.

Out of scope:

- Changes to the private-access detection semantics themselves.
- New execution-surface private-access exceptions beyond migrating the tracked existing inventory.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=execution-surface private-access exceptions require owner, reason, and
  review expiry metadata and fail proof when stale or anonymous; facet:surface=cli,docs,schema;
  facet:consumer=human,agent

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/execution_surface_private_access.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/execution_surface_private_access_policy.py
    ```

  - `tests/unit/di_effect_tooling/test_execution_surface_private_access_policy.py`
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing exceptions stay valid only when they carry accountable renewal metadata.
  - The checker entrypoint remains stable because enforcement still consumes flattened pair values.
