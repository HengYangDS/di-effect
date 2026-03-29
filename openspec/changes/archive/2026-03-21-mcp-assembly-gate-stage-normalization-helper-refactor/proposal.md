---
id: CHG-20260321-mcp-assembly-gate-stage-normalization-helper-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Centralize gate-stage normalization and env accumulation helpers in MCP assembly runtime.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly.py
---

# MCP Assembly Gate Stage Normalization Helper Refactor

---

## Summary

Refactored `mcp/runtime/assembly.py` by:

1. introducing `_normalize_gate_stage_name` and reusing it across gate base/provider/profile
   normalization paths.

1. introducing `_extend_unique_names` and reusing it for ordered `required_env` accumulation during
   profile assembly.

---

## Why

Gate stage validation and unique-env accumulation logic appeared in multiple branches. Shared
helpers reduce divergence risk while keeping validation semantics intact.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly.py)

---

## Spec Delta

No schema, profile resolution, or gate semantics changed. This is structural deduplication only.

---

## Risks

1. Miswired helper parameters could alter error context fields for invalid gate stages.

---

## Validation

1. `python -m pytest tests/unit/di_effect_tooling/test_mcp_assembly.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Restore inline gate-stage validation branches in base/provider/profile normalizers.
1. Restore per-loop env accumulation in `_build_profile_resources_and_env`.

---

## Migration Notes

No migration needed. This is an internal runtime assembly refactor.

---

## Evidence

- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/assembly.py)
