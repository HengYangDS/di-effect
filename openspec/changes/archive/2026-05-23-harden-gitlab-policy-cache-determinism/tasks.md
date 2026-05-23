# Tasks: Harden GitLab Policy Cache Determinism

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-05-23

---

## Change Preparation

- [x] 0.1 Confirm remote policy cache misses are not caused by cache path declarations.
- [x] 0.2 Confirm GitLab Runner cache storage can fragment warm state across Docker runner slots.

---

## Implementation

- [x] 1.1 Serialize hosted GitLab policy cache writeback with a resource group.
- [x] 1.2 Update CI parity guidance for deterministic Runner cache storage.

---

## Validation

- [x] 2.1 Add focused template tests for the serialized hosted GitLab cache writer.
