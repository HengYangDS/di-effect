---
id: CHG-20260321-mcp-cli-template-overlay-helper-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Share template+overlay loading and merge helpers across MCP CLI commands.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py
---

# MCP CLI Template Overlay Helper Refactor

---

## Summary

Refactored `mcp/cli.py` by adding:

1. `_load_template_and_shared_overlay` for shared template rendering and optional profile overlay
   loading.

1. `_merge_template_with_shared` for deterministic merge ordering (`shared` then `template`).

Then reused these helpers in `install`, `render`, and `gate`.

---

## Why

Those commands repeated the same template/overlay assembly workflow. Shared helpers lower
maintenance cost and keep merge behavior aligned.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py)

---

## Spec Delta

No CLI feature behavior changed. Refactor preserves existing rendering and gate payload semantics.

---

## Risks

1. Helper wiring mistakes could alter shared-overlay precedence in merged payloads.

---

## Validation

1. `python -m pytest tests/unit/di_effect_tooling/test_mcp_cli.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Restore per-command inline template rendering and shared-overlay resolution code.
1. Remove `_load_template_and_shared_overlay` and `_merge_template_with_shared`.

---

## Migration Notes

No migration needed. This is an internal MCP CLI structure refactor.

---

## Evidence

- [packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py)
