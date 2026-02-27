# Relocate Agent Guidance And Layout Schema

## Date

2026-02-23

---

## Summary

- Moved agent guidance from `.codex/` to `rules/agents/`.
- Relocated `module_layout.schema.json` to `rules/lint/` and updated references.
- Removed stale tool-specific artifacts (`.ai/mcp/mcp.json`, `documentation-quality.yml`).
- Updated the deployment checklist to reflect CI doc checks after workflow removal.

---

## Impacted Modules

- `rules/agents/AGENTS.md`
- `rules/agents/AUTONOMY_DEFAULTS.md`
- `rules/lint/module_layout.schema.json`
- [rules/guidelines.md](../rules/guidelines.md)
- `rules/lint/README.md`
- `docs/ssot/00_DEPLOYMENT_CHECKLIST.md`
- `scripts/checks/check_module_layout.py`
- `scripts/maintenance/normalize_module_layout.py`
- `scripts/checks/check_spec_deltas.py`
- `.ai/mcp/mcp.json` (removed)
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

## Migration Notes

- Replace `.codex/AGENTS.md` references with `rules/agents/AGENTS.md`.
- Replace `.codex/AUTONOMY_DEFAULTS.md` references with `rules/agents/AUTONOMY_DEFAULTS.md`.
- Replace `.codex/module_layout.schema.json` with `rules/lint/module_layout.schema.json`.
