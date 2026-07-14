# Proposal: Capability Pack Authoring Contract

---

## Why

Current capability packs expose pack manifests and compact contract refs, but the contract does not
yet make the full authoring lifecycle machine-readable. Agents can see required profile fields and a
runtime-plan boundary, but they cannot cheaply tell which refs declare, compose, validate, evidence,
and lower the pack into the current LTS runtime plan path.

This slice generalizes the current data/orchestration gold path without claiming target backend
execution. Quant/data-platform scenarios remain profile/check/plan/workcell/local proof evidence
flows under current runtime line.

---

## What Changes

In scope:

- Extend capability pack contracts with authoring stages and compact refs for declaration,
  composition, validation, evidence, and runtime-plan lowering.
- Project those refs through catalog, readiness capsule, profile template metadata, and profile
  check payloads.
- Prove the quant data-platform profile can select the data-pipeline capability pack and surface the
  authoring/lowering refs without target backend execution.

Out of scope:

- Provider execution, provider persistence, target data-engine execution, target scheduler
  execution, model registry support, or Python 3.12-only backend activation.
- A new capability framework that bypasses the existing data/orchestration runtime-plan path.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=capability-pack-authoring-contract; reuse=extend; change=current LTS
  capability packs must expose declaration, composition, validation, proof, evidence, and
  runtime-plan lowering refs before downstream target support is claimed; facet:lifecycle=runtime

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/capability_packs.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/readiness/projection.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/templates.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/check_cli.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/explain.py`
  - `tests/unit/di_effect_contracts/test_transition_runtime_contracts.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/`
  - `openspec/specs/data-platform/spec.md`

- Interfaces, migrations, or operational risks:

  - JSON payloads gain additive contract fields. Existing field names and command behavior remain
    unchanged.
  - Current support still stops at profile/check/plan/workcell/local evidence closure.
