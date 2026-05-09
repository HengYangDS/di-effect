# Proposal: Sync Work-Tracking Provider Contract

---

## Why

The repository already defines a local-first single-master work-tracking model and already ships a
provider-contract checker. Drift can still survive because the checker is not part of the standard
blocking `run_policy` lane and because it does not validate the default work-tracking MCP profile
against the provider policy.

This change closes that enforcement gap without changing runtime authority semantics. It keeps
`control_plane` as the current default/master provider and makes the existing contract executable
across both policy closure and changed-scope universal-gate proof routing.

---

## What Changes

In scope:

- Add a blocking `run_policy` step for the work-tracking provider contract.
- Add a dedicated universal-gate proof set for provider-contract assets.
- Extend the provider-contract checker to validate default-provider and provider-to-profile MCP
  alignment.
- Add targeted tests for checker behavior, policy step wiring, and proof routing.

Out of scope:

- Change the configured work-tracking default provider or single-master provider.
- Redesign global MCP assembly defaults outside the work-tracking capability.
- Introduce new provider types, migration workflows, or runtime authority changes.

---

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `control-plane-coordination`: change=make work-tracking provider-contract drift blocking in policy
  and proof lanes; facet:proof=policy-gate

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/provider_contract.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/work_tracking_commands.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/step_builder.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog`
  - `system/pivots.toml`
  - `tests/unit/di_effect_tooling/repo/work_tracking/`
  - `tests/unit/di_effect_tooling/repo/work_tracking/workflow/test_steps.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/governance_kernel/reporting/cli/test_universal_gate.py
    ```

- Interfaces, migrations, or operational risks:

  - `run_policy` gains one additional blocking static check.
  - Universal gate gains one additional work-tracking proof surface for relevant contract assets.
  - Failures indicate pre-existing contract drift; no runtime provider migration is introduced.
