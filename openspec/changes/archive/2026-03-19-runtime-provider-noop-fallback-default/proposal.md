---
id: CHG-20260319-runtime-provider-noop-fallback-default
status: accepted
owner: unassigned
date: 2026-03-19
summary: Change runtime-provider fallback from decp2 to noop for non-native work providers.
links:
  spec:
  decision:
ssot_refs: []
---

# Runtime provider noop fallback default

---

## Summary

- Change `di_effect_tooling.workflow.runtime_provider` fallback runtime from `decp2` to `noop`.
- Non-native work providers (for example `youtrack`) now resolve runtime strategy to `noop-fallback`.
- Keep explicit runtime override behavior unchanged.
- Add unit coverage in runtime-provider and workflow-layer tests.

---

## Why

- Remove implicit legacy-control-plane-centric execution path for providers that do not have native runtime support yet.
- Avoid accidental coupling and side effects when running local-first YouTrack/GitLab control-plane flows.
- Preserve safe execution semantics until provider-native runtime adapters are implemented.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/di_effect_tooling/test_runtime_provider.py tests/unit/scripts/test_run_agentic_workflow.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py)
- [tests/unit/di_effect_tooling/test_runtime_provider.py](../../../../tests/unit/di_effect_tooling/test_runtime_provider.py)
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)

---

## Spec Delta

- None (runtime fallback policy tightening).

---

## Risks

- Medium-low: workflows relying on implicit `decp2` fallback must now pass explicit `--runtime-provider decp2`.

---

## Rollback

- Restore `_RUNTIME_FALLBACK_PROVIDER = 'decp2'` in `runtime_provider.py`.

---

## Migration Notes

- If legacy automation expects implicit legacy control-plane runtime fallback, set `--runtime-provider decp2` explicitly during migration window.

---

## Evidence

- [tests/unit/di_effect_tooling/test_runtime_provider.py](../../../../tests/unit/di_effect_tooling/test_runtime_provider.py)
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)
