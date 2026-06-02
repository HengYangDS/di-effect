# Proposal: CLI Cyclopts Governance Language Leaves Migration

---

## Why

Cyclopts migration should keep converting real read-only command-plane leaves, not stall at policy
discussion. The next coherent closure is the governance language check cluster: these commands guard
active repo language against residue such as AI signatures, obsolete selector terms, retired kernel
terms, opaque stage markers, and historical work-tracking authority drift.

This extends the bounded pilot while preserving Typer as the root framework and avoiding wrapper
modules or duplicate authority surfaces.

## What Changes

In scope:

- Migrate these read-only governance language checks from callable bindings to Cyclopts app
  bindings:

  - `repo.check.governance.ai-signature-residue`
  - `repo.check.governance.phase-selector-residue`
  - `repo.check.governance.retired-terms`
  - `repo.check.governance.stage-markers`
  - `repo.check.governance.work-tracking-convergence`

- Keep issue collection and policy ownership in the existing implementation modules.
- Declare the migrated tool ids in the bounded Cyclopts pilot command set.
- Update command registry, policy tests, command-plane pilot tests, and help/smoke evidence.

Out of scope:

- Global Typer replacement.
- Migration of mutating commands.
- Rewriting governance terminology policy.
- CI runtime, dependency posture, or Python epoch changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-governance-language-leaves; reuse=extend;
  change=read-only governance language residue checks join the bounded Cyclopts pilot through
  synchronized policy, registry, help, smoke, and test evidence; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- Policy:

  - `.config/tooling/repo/cli_framework.toml`

- Registry:

  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`

- Command modules:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/ai_signature_residue.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/phase_selector_residue.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/retired_terms.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/stage_markers.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/work_tracking_convergence.py
    ```

- Tests and locks:

  - `tests/unit/di_effect_tooling/repo/runtime/test_command_plane_cyclopts_pilots.py`
  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py`
  - `resources/locks/cli-help-contract.lock.json`
