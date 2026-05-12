# Tasks: Fix Pre-Push Strict Audit

---

## Status

- State: implemented
- Progress: 8/8 completed
- Last Updated: 2026-05-12

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Record the lightweight design decision for strict-audit type-surface hardening.

---

## Implementation

- [x] 1.1 Replace explicit `Any` in the MCP smoke command with concrete runtime types.
- [x] 1.2 Add missing pytest fixture and fake-command annotations in focused tests.
- [x] 1.3 Regenerate quality tooling inventory artifacts.

---

## Validation

- [x] 2.1 Run focused Ruff format/check for changed Python files.
- [x] 2.2 Run strict quality audits and changed tests.
