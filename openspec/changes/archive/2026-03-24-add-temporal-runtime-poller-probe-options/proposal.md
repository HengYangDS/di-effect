# Proposal: Add Temporal runtime poller probe options

---

## Why

Expose Temporal address/task-queue probe controls in runtime doctor so deployments can enforce poller readiness thresholds.

---

## What Changes

In scope:

- [scripts/maintenance/manage_temporal_runtime.py](../../../../scripts/maintenance/manage_temporal_runtime.py)

  - Add CLI options for Temporal address and task queue probe controls.
  - Add minimum workflow/activity poller thresholds.
  - Thread new options into runtime execution args.

- [tests/unit/scripts/test_manage_temporal_runtime.py](../../../../tests/unit/scripts/test_manage_temporal_runtime.py)

  - Extend doctor-path tests to cover task queue poller probe behavior and related threshold failures.

Out of scope:

- Schedule definition changes.
- Docker compose topology changes.

---

## Impact

- Affected specs:

  - [OpenSpec agentic-oriented spec group](../../../specs/README.md#agentic-oriented)

- Affected code/tests:

  - [scripts/maintenance/manage_temporal_runtime.py](../../../../scripts/maintenance/manage_temporal_runtime.py)
  - [tests/unit/scripts/test_manage_temporal_runtime.py](../../../../tests/unit/scripts/test_manage_temporal_runtime.py)

- Validation:

  - Keep the targeted checks for this change green before archive.

---

## Design Notes

Introduce additive options with defaults matching current behavior, then wire them through doctor execution paths for explicit readiness gating.
