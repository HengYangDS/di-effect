# Tasks: Add Temporal runtime poller probe options

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-28

---

## Completed Work

---

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in [OpenSpec agentic-oriented spec group](../../../specs/README.md#agentic-oriented)
- [x] 1.3 Capture technical approach in `design.md`

---

## 2. Runtime Doctor Controls

- [x] 2.1 Add CLI options for Temporal address and task-queue probe controls in `manage_temporal_runtime.py`
- [x] 2.2 Add minimum workflow and activity poller threshold options
- [x] 2.3 Thread the new probe controls into runtime execution args and readiness evaluation

---

## 3. Validation

- [x] 3.1 Extend `tests/unit/scripts/test_manage_temporal_runtime.py` to cover task-queue probe behavior and threshold failures
- [x] 3.2 Verify the existing Temporal runtime test surface still passes
