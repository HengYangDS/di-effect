---
id: CHG-20260310-openspec-layout-guard
status: withdrawn
owner: architecture-committee
date: 2026-03-10
summary: Enforce OpenSpec artifact placement so markdown records cannot be added to legacy flat roots.
links:
  spec: openspec/specs/active/0001-open-spec-process.md
  decision: openspec/decisions/active/0001-open-spec-governance.md
ssot_refs:
  - docs/ssot/guides/reference/12_SPEC_WORKFLOW.md
---

# OpenSpec Layout Guard

## Summary

Added a layout validation rule in `check_spec_deltas` that rejects OpenSpec markdown files placed
directly under `openspec/specs/`, `openspec/decisions/`, or `openspec/changes/` (except control files), forcing artifacts into
`active/` or `archive/`.

---

## Why

- Prevent accidental reintroduction of legacy flat OpenSpec layout.
- Keep migration invariants enforceable by automation instead of human memory.
- Ensure future code+spec submissions stay aligned with canonical topology.

---

## Impacted Modules

- `scripts/checks/check_spec_deltas.py`
- `tests/unit/scripts/test_check_spec_deltas.py`

---

## Spec Delta

- Introduced explicit OpenSpec layout checks for markdown paths.
- Control files remain allowed at root: `README.md` and `template.md`.
- Added unit coverage for legacy-root rejection behavior.

---

## Risks

- Existing local branches with flat-path OpenSpec drafts will fail quality gates until paths are
  migrated.

---

## Validation

- `python -m ruff check scripts/checks/check_spec_deltas.py tests/unit/scripts/test_check_spec_deltas.py`
- `python -m pytest --no-cov tests/unit/scripts/test_check_spec_deltas.py tests/unit/scripts/test_capture_rollout_checkpoint.py`

---

## Rollback

- Revert this change and restore previous `check_spec_deltas` behavior.

---

## Migration Notes

- Move any draft OpenSpec markdown from flat roots into `active/` before committing.

---

## Evidence

- Local validation command outputs from the commands listed in `Validation`.
