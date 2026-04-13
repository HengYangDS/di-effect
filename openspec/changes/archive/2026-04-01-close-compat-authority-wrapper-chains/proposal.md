# Proposal: close-compat-authority-wrapper-chains

______________________________________________________________________

## Why

The first compatibility-authority hardening change established canonical authorities and a wrapper
proof gate, but one gap remained: same-module wrapper chains such as `to_pmap -> pmap -> map_backend` could still hide behind an allowlisted first hop.

This follow-up closes that gap by resolving passthrough chains to their canonical target, then
removing routine call-site reliance on the legacy alias while keeping the remaining aliases
explicit, owned, and reviewable in policy.

______________________________________________________________________

## What Changes

In scope:

- Resolve transitive same-module passthrough wrapper chains in the compatibility-authority checker.
- Record `pmap` and `to_pmap` as explicit legacy exceptions with owner/reason/expiry metadata.
- Update touched call sites and implementation guidance to prefer `pmap`.
- Fail proof-baseline validation when wrapper exceptions are anonymous or within the renewal
  window.

Out of scope:

- A broader redesign of persistent-map helper APIs.
- New proof-lane stages or hosted workflow changes.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: change=transitive wrapper chains to governed compatibility authorities fail
  closed unless each retained alias is explicitly allowlisted; facet:surface=docs,schema;
  facet:consumer=human,agent
- `proof-baseline`: change=compatibility-authority wrapper exceptions require owner, reason, and
  review expiry metadata and fail proof when stale or anonymous; facet:surface=cli,docs,schema;
  facet:consumer=human,agent

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/compat_capability_authority.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py`
  - `scripts/checks/check_compat_capability_authority.py`
  - `tests/unit/di_effect_tooling/test_compat_capability_authority_policy.py`
  - `tests/unit/scripts/test_check_compat_capability_authority.py`
  - `packages/di-effect-core/src/di_effect_core/collections/pmap.py`
  - `packages/di-effect-core/src/di_effect_core/scope/builder.py`
  - `packages/di-effect-data/src/di_effect_data/pipeline/spec/normalization.py`
  - `packages/di-effect-events/src/di_effect_events/events.py`
  - `packages/di-effect-stream/src/di_effect_stream/scopes/core.py`
  - `packages/di-effect-web/src/di_effect_web/scopes.py`
  - `openspec/specs/proof-baseline/spec.md`
  - `docs/adr/accepted/adr-032-compatibility-base-boundary.md`

- Interfaces, migrations, or operational risks:

  - Legacy wrapper aliases remain possible only when the policy marks them explicit exceptions with
    accountable renewal metadata.
