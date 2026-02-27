# Rules Reorganization and ACP-2 Integration

## Date

2026-02-27

---

## Summary

- Added a rules system index and clarified rule placement.
- Integrated ACP-2 coordination under rules/agents and removed root AGENTS.md.
- Streamlined agent guidance to avoid duplicating engineering rules.
- Added coordination doc and updated guidelines navigation.
- Split guidelines content into [rules/guidelines/](../rules/guidelines/) with an index entrypoint
  and bundle generator.
- Added a docs redirect for guidelines under
  [docs/rules/guidelines.md](../docs/rules/guidelines.md).
- Aligned ACP-2 CLI implementation with Typer-based CLI policy.
- Renamed autonomy defaults to `rules/agents/AUTONOMY.md` for a tighter rules layout.
- Moved ACP-2 config paths under `.config/tooling/agents/` (score.toml + git.toml).

---

## Impacted Modules

- `rules/README.md`
- `rules/agents/AGENTS.md`
- `rules/agents/AUTONOMY.md` (renamed)
- `rules/agents/COORDINATION.md`
- [rules/guidelines.md](../rules/guidelines.md)
- [rules/guidelines/](../rules/guidelines/) (content split)
- [docs/rules/guidelines.md](../docs/rules/guidelines.md)
- `scripts/agents/agent.py`
- `scripts/agents/cli.py`
- `scripts/maintenance/generate_guidelines_bundle.py`
- `AGENTS.md` (removed)

---

## Spec Delta

- None.

---

## Risks

- ACP-1 users must migrate to ACP-2 tooling and paths.
- Agent CLI now uses Typer; scripted workflows relying on argparse exit codes may need adjustment.

---

## Validation

- python -m ruff check scripts/agents
- python -m scripts.sync.update_design_doc_counts --check
- python -m scripts.run.run_policy --mode scheduled

---

## Migration Notes

- Use `rules/agents/COORDINATION.md` and `python -m scripts.agents.cli init`.
- Remove any reliance on `var/agents/*` workflows.
- CLI flags remain compatible; implementation now follows Typer conventions.
- Move `.config/agents/score.json` to `.config/tooling/agents/score.toml`.
- Move `.config/agents/git.json` to `.config/tooling/agents/git.toml`.
