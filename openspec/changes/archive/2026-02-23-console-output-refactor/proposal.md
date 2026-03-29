---
id: CHG-20260223-console-output-refactor
status: accepted
owner: unassigned
date: 2026-02-23
summary: Added `di_effect_stdlib.logging.output.ConsoleOutput` to provide structured console output with optional structlog/rich support and JSON-safe fallback.
links:
  spec:
  decision:
ssot_refs: []
---

# Consolidate Console Output Helpers

---

## Summary

- Added `di_effect_stdlib.logging.output.ConsoleOutput` to provide structured console output with
  optional structlog/rich support and JSON-safe fallback.

- Routed script logging helpers through ConsoleOutput and safe-encoding for JSON payloads.
- Migrated examples and documentation to import ConsoleOutput from stdlib and removed the
  examples-only output helper.

- Added rich to the stdlib logging extra to enable RichHandler output when available.
- Added unit coverage for ConsoleOutput helpers and formatting paths.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py)
- [packages/di-effect-stdlib/pyproject.toml](../../../../packages/di-effect-stdlib/pyproject.toml)
- `scripts/_shared/_logging.py`
- [examples/\*\*](../../../../examples)
- [docs/\*\*](../../../../docs)
- `examples/_shared/output.py` (removed)
- [tests/unit/di_effect_stdlib/test_logging_output.py](../../../../tests/unit/di_effect_stdlib/test_logging_output.py)

---

## Spec Delta

- None.

---

## Risks

- Example imports now reference stdlib logging output instead of examples-only helpers.
- Script output now uses ConsoleOutput when no explicit stream/file override is provided.

---

## Validation

```bash
DI_EFFECT_MODULE_LAYOUT_FULL=1 python -m scripts.checks.check_module_layout
python -m scripts.checks.check_pyproject_layout -p di-effect-stdlib
```

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Update any external references to `examples._shared.output` to the new stdlib import path.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
