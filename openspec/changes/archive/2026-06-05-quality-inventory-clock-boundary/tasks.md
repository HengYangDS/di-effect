# Tasks: Quality Inventory Clock Boundary

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-06-06

---

## 1. Implementation

- [x] 1.1 Make the quality-tool inventory payload builder receive explicit `generated_at_utc`.
- [x] 1.2 Inject core `Clock` into the quality-tool inventory CLI runtime timestamp boundary.
- [x] 1.3 Preserve canonical `Z` timestamp rendering.

## 2. Proof

- [x] 2.1 Add deterministic unit coverage for CLI-to-payload generated timestamps.
- [x] 2.2 Run focused tests, static checks, and OpenSpec validation.
