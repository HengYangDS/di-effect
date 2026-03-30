---
id: CHG-20260227-rules-reorg
status: accepted
owner: unassigned
date: 2026-02-27
summary: Added a rules system index and clarified rule placement.
links:
  spec:
  decision:
ssot_refs: []
---

# Rules Reorganization and DECP-2 Integration

---

## Summary

- Added a rules system index and clarified rule placement.
- Integrated DECP-2 coordination under [rules/agents/](../../../../rules/agents/) and removed root
  agents.md.
- Streamlined agent guidance to avoid duplicating engineering rules.
- Added coordination doc and updated guidelines navigation.
- Split guidelines content into [rules/guidelines/](../../../../rules/guidelines/) with an index entrypoint
  and bundle generator.
- Added a docs redirect for guidelines under
  [rules/guidelines.md](../../../../rules/guidelines.md).
- Aligned DECP-2 CLI implementation with Typer-based CLI policy.
- Renamed autonomy defaults to [rules/agents/autonomy.md](../../../../rules/agents/autonomy.md)
  for a tighter rules layout.
- Moved DECP-2 config paths under
  [`.config/tooling/agents/`](../../../../.config/tooling/agents/) (score.toml + git.toml).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [rules/README.md](../../../../rules/README.md)
- [rules/agents/agents.md](../../../../rules/agents/agents.md)
- [rules/agents/autonomy.md](../../../../rules/agents/autonomy.md) (renamed)
- [rules/agents/coordination.md](../../../../rules/agents/coordination.md)
- [rules/guidelines.md](../../../../rules/guidelines.md)
- [rules/guidelines/](../../../../rules/guidelines/) (content split)
- [rules/guidelines.md](../../../../rules/guidelines.md)
- `scripts/agents/agent.py`
- `scripts/agents/cli.py`
- [scripts/maintenance/generate_guidelines_bundle.py](../../../../scripts/maintenance/generate_guidelines_bundle.py)
- [agents.md](../../../../agents.md) (removed)

---

## Spec Delta

- None.

---

## Risks

- Agent CLI now uses Typer; scripted workflows relying on argparse exit codes may need adjustment.

---

## Validation

- python -m ruff check scripts/agents
- python -m scripts.sync.update_design_doc_counts --check
- python -m scripts.run.run_policy --mode scheduled

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
