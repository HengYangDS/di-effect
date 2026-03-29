---
id: CHG-20260321-manage-autonomy-runtime-ci-probe-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Consolidate repeated docker CI probe failure payload construction in manage_autonomy_runtime.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/maintenance/manage_autonomy_runtime.py
---

# Manage Autonomy Runtime CI Probe Refactor

---

## Summary

Extracted `_docker_ci_not_checked` in `manage_autonomy_runtime.py` and replaced duplicated
failure-return dictionaries in `_collect_docker_ci_toolchain_status`.

---

## Why

The CI probe function repeated the same failure payload schema across multiple branches. A shared
constructor keeps payload shape consistent and reduces copy/paste drift.

---

## Impacted Modules

- [scripts/maintenance/manage_autonomy_runtime.py](../../../../scripts/maintenance/manage_autonomy_runtime.py)

---

## Spec Delta

No behavior change intended. Failure reasons and payload fields remain equivalent to previous
branches.

---

## Risks

1. Payload-key parity can regress if helper callsites omit required extras.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_manage_autonomy_runtime.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Re-inline failure dictionaries in `_collect_docker_ci_toolchain_status`.
1. Remove `_docker_ci_not_checked`.

---

## Migration Notes

No migration needed; this is internal control-flow cleanup.

---

## Evidence

- [scripts/maintenance/manage_autonomy_runtime.py](../../../../scripts/maintenance/manage_autonomy_runtime.py)
