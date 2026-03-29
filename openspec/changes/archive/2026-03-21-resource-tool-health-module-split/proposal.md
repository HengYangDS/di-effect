---
id: CHG-20260321-resource-tool-health-module-split
status: accepted
owner: codex
date: 2026-03-21
summary: Split resource tool health-check execution into a dedicated helper module.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/generate/resource_tool.py
  - scripts/generate/resource_tool_health.py
---

# Resource Tool Health Module Split

---

## Summary

Extracted resource health-check execution from `scripts/generate/resource_tool.py` into
`scripts/generate/resource_tool_health.py` and added focused unit tests.

---

## Why

`resource_tool.py` exceeded module-size hard limit and mixed CLI wiring with execution workflow
details. The split reduces single-file responsibility and keeps the CLI command surface stable.

---

## Impacted Modules

- [scripts/generate/resource_tool.py](../../../../scripts/generate/resource_tool.py)
- [scripts/generate/resource_tool_health.py](../../../../scripts/generate/resource_tool_health.py)
- [tests/unit/scripts/test_resource_tool_health.py](../../../../tests/unit/scripts/test_resource_tool_health.py)

---

## Spec Delta

The `resource-tool health` command now delegates check execution to
`scripts/generate/resource_tool_health.py::_run_health_checks`, while preserving the command chain
and output contract.

---

## Risks

1. Future health-check command additions must be reflected in the helper module.
1. Cross-module helper use requires keeping script-private-access policy green.

---

## Rollback

1. Move `_run_health_checks` logic back into `scripts/generate/resource_tool.py`.
1. Remove `scripts/generate/resource_tool_health.py` and its unit tests.

---

## Migration Notes

No runtime data migration is required. CLI arguments and output semantics stay unchanged.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_resource_tool_health.py --no-cov`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Evidence

- [tests/unit/scripts/test_resource_tool_health.py](../../../../tests/unit/scripts/test_resource_tool_health.py)
