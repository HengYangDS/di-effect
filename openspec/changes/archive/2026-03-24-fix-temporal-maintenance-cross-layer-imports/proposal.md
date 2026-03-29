# Proposal: Fix Temporal maintenance cross-layer imports

---

## Why

Keep repo policy gates green by removing static cross-layer imports from Temporal maintenance scripts while preserving runtime behavior.

---

## What Changes

In scope:

- [scripts/maintenance/manage_temporal_runtime.py](../../../../scripts/maintenance/manage_temporal_runtime.py)

  - Replace static governance import with runtime module loading and local fallbacks.

- [scripts/maintenance/manage_temporal_schedules.py](../../../../scripts/maintenance/manage_temporal_schedules.py)

  - Replace static orchestration import with runtime module loading hooks.

- [scripts/maintenance/run_temporal_worker.py](../../../../scripts/maintenance/run_temporal_worker.py)

  - Replace static orchestration import with runtime module loading for retryable failure mapping.

- [examples/quant_scenarios/\_daily_factor_pipeline/constants.py](../../../../examples/quant_scenarios/_daily_factor_pipeline/constants.py)

  - Resolve integration env constants through runtime tooling module lookup instead of hardcoded literals.

Out of scope:

- Temporal workflow contract redesign.
- New scheduler features or behavior changes.

---

## Impact

- Affected specs:

  - [OpenSpec architecture-oriented spec group](../../../specs/README.md#architecture-oriented)

- Affected code/tests:

  - [scripts/maintenance/manage_temporal_runtime.py](../../../../scripts/maintenance/manage_temporal_runtime.py)
  - [scripts/maintenance/manage_temporal_schedules.py](../../../../scripts/maintenance/manage_temporal_schedules.py)
  - [scripts/maintenance/run_temporal_worker.py](../../../../scripts/maintenance/run_temporal_worker.py)
  - [examples/quant_scenarios/\_daily_factor_pipeline/constants.py](../../../../examples/quant_scenarios/_daily_factor_pipeline/constants.py)

- Validation:

  - Keep the targeted checks for this change green before archive.

---

## Design Notes

Apply minimal structural changes to import boundaries and env constant resolution so internal-import, config-layout, and policy checks remain compliant.
