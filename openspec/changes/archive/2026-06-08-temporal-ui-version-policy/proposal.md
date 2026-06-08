# Proposal: Temporal UI Version Policy

---

## Why

The tracked Temporal Compose runtime now uses `temporalio/ui:2.51.0`, but the runtime governance
policy still required the previous UI image token. That drift makes the focused policy lane reject
the current canonical runtime surface even though the Compose file is already updated.

The repair should keep the policy check as the authority for Temporal runtime image drift while
making its required image inventory match the tracked Compose runtime.

---

## What Changes

In scope:

- Update the Temporal runtime governance image policy to require `temporalio/ui:2.51.0`.
- Add focused unit coverage for accepting the current UI image and rejecting the stale image token.
- Record the runtime-readiness expectation that Temporal image policy follows the tracked Compose
  runtime surface.

Out of scope:

- Changing Temporal server or admin-tools versions.
- Changing Docker Compose service topology.
- Relaxing Temporal runtime governance.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=temporal-ui-image-policy-sync-20260608; reuse=extend; change=Temporal
  runtime governance must keep required Compose image tokens synchronized with the tracked Temporal
  Compose runtime, including the current UI image; facet:lifecycle=validation,runtime;
  facet:surface=cli,schema; facet:authority=repo-local; facet:execution=container

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/temporal/governance.py
    ```

  - `tests/unit/di_effect_tooling/repo/runtime/checks/cli/temporal/test_governance.py`
  - `openspec/specs/runtime-readiness/spec.md`

- Interfaces, migrations, or operational risks:

  - No CLI surface changes.
  - No runtime migration; this aligns policy with the already tracked Compose image.
