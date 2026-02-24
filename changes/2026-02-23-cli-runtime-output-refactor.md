# CLI Output and Runtime Refactor

## Date

2026-02-23

---

## Summary

- Moved CLI output/runtime helpers into di_effect_cli.
- Added logging formatting helpers for shared JSON/text formatting.
- Updated scripts/tools imports and removed scripts/\_shared CLI/logging wrappers.
- Aligned evidence timestamp formatting with stdlib logging helpers.
- Default CLI output now routes through stdlib ConsoleOutput (structlog/rich when available).

---

## Impacted Modules

- `packages/di-effect-cli/src/di_effect_cli/output.py`
- `packages/di-effect-cli/src/di_effect_cli/runtime.py`
- `packages/di-effect-stdlib/src/di_effect_stdlib/logging/formatting.py`
- `packages/di-effect-stdlib/src/di_effect_stdlib/logging/output.py`
- `packages/di-effect-cli/pyproject.toml`
- `sitecustomize.py`
- `scripts/_shared/_evidence.py`
- `scripts/**`
- `tools/**`
- `tests/unit/di_effect_cli/test_output.py`
- `tests/unit/di_effect_cli/test_runtime.py`
- `tests/unit/di_effect_stdlib/test_logging_output.py`

---

## Spec Delta

- None.

---

## Risks

- Verify stderr JSON payloads with downstream tooling.

---

## Validation

- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Migration Notes

- Scripts/tools now import `di_effect_cli.output`/`di_effect_cli.runtime` instead of
  `scripts._shared` CLI/logging helpers.
- Stream overrides (`file=`/`stream=`) still write directly with formatted text/JSON.
