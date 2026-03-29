---
id: CHG-20260223-agent-guides-reorg
status: accepted
owner: unassigned
date: 2026-02-23
summary: Moved agent guidance from `.codex/` to `rules/agents/`.
links:
  spec:
  decision:
ssot_refs: []
---

# Relocate Agent Guidance And Layout Schema

---

## Summary

- Moved agent guidance from `.codex/` to `rules/agents/`.
- Relocated `module_layout.schema.json` to `rules/lint/` and updated references.
- Removed stale tool-specific artifacts (`.ai/mcp/mcp.json`, `documentation-quality.yml`).
- Updated the deployment checklist to reflect CI doc checks after workflow removal.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [rules/agents/agents.md](../../../../rules/agents/agents.md)
- `rules/agents/AUTONOMY_DEFAULTS.md`
- [rules/lint/module_layout.schema.json](../../../../rules/lint/module_layout.schema.json)
- [rules/guidelines.md](../../../../rules/guidelines.md)
- [rules/lint/README.md](../../../../rules/lint/README.md)
- `docs/ssot/00_DEPLOYMENT_CHECKLIST.md`
- [scripts/checks/check_module_layout.py](../../../../scripts/checks/check_module_layout.py)
- [scripts/maintenance/normalize_module_layout.py](../../../../scripts/maintenance/normalize_module_layout.py)
- [scripts/checks/check_spec_deltas.py](../../../../scripts/checks/check_spec_deltas.py)
- [.ai/mcp/mcp.json](../../../../.ai/mcp/mcp.json) (removed)
- `.github/workflows/documentation-quality.yml` (removed)

---

## Spec Delta

- `docs/ssot/00_DEPLOYMENT_CHECKLIST.md`

---

## Risks

- External tooling expecting `.codex/` paths may break; update integrations to new locations.

---

## Validation

- `python -m pre_commit run --all-files`
- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Replace `.codex/agents.md` references with `rules/agents/agents.md`.
- Replace `.codex/AUTONOMY_DEFAULTS.md` references with `rules/agents/AUTONOMY_DEFAULTS.md`.
- Replace `.codex/module_layout.schema.json` with `rules/lint/module_layout.schema.json`.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
