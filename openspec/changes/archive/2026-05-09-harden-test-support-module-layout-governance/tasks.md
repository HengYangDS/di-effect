# Tasks: harden-test-support-module-layout-governance

---

## Status

- State: implemented
- Progress: 11/11 completed
- Last Updated: 2026-05-09

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Record design decisions for schema, normalizer, policy-scope, and fixed-point behavior.

---

## Implementation

- [x] 1.1 Add `test_support` module-layout context and target coverage for root and nested
  underscore test helper modules.
- [x] 1.2 Preserve package-boundary targeting for `tests/**/__init__.py`.
- [x] 1.3 Update normalizer classification and section ordering for proof support public APIs.
- [x] 1.4 Make rebuild/scaffold output formatter-stable for import groups and top-level definitions.
- [x] 1.5 Promote module-layout policy/tooling changes to full layout proof in changed-scope runs.

---

## Validation

- [x] 2.1 Normalize existing underscore test support modules.
- [x] 2.2 Add focused regression tests for context resolution, section enforcement, rebuild
  stability, and full-scan promotion.
- [x] 2.3 Run targeted pytest, ruff, full module-layout, governed-python, python-blank-lines, JSON
  schema, agent-directives, and import-smoke validation.
