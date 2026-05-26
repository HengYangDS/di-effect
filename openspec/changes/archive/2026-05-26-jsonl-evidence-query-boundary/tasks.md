# Tasks: JSONL Evidence Query Boundary

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-05-26

---

## 1. Implementation

- [x] Add shared streaming and tail JSONL read helpers.
- [x] Route JSON parsing through the existing optional `orjson` backend.
- [x] Refactor Chronicle, MCP service evidence, policy timing, workflow summary, and skill evidence
  consumers to use bounded JSONL reads.
- [x] Add focused tests for large JSONL evidence and bounded query behavior.

## 2. Validation

- [x] Validate OpenSpec, focused tests, skill gates, and changed-scope policy.
