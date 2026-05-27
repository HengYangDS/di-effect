# Tasks: JSONL Byte-Bounded Evidence Reads

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-27

---

## 1. Implementation

- [x] Extend canonical JSONL tail helpers with an optional byte budget.
- [x] Update skill opportunity evidence readers to use row+byte-bounded JSONL tails.
- [x] Update MCP service evidence and policy timing readers to use row+byte-bounded JSONL tails.
- [x] Update evidence storage audit strategy text and payload with the tail sample byte limit.
- [x] Add focused tests for byte-bounded tail semantics and affected consumers.
- [x] Update skill proof coverage for JSONL evidence query boundaries.

## 2. Validation

- [x] Run focused unit tests for JSONL, MCP service evidence, policy timing, and skill evidence.
- [x] Run skill-scan/proof and OpenSpec validation.
- [x] Run changed-scope policy.
