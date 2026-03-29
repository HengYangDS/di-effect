---
id: CHG-20260228-run-docs-copy-source
status: accepted
owner: unassigned
date: 2026-02-28
summary: Added a cross-platform copy-source guard to avoid `_sources` path-length failures in Sphinx builds unless explicitly overridden.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs Copy-Source Guard and Doc Formatting

---

## Summary

- Added a cross-platform copy-source guard to avoid `_sources` path-length failures in Sphinx builds
  unless explicitly overridden.

- Centralized missing agent-id messaging in the DECP-2 CLI and added a doc-change classifier runbook
  entry with reporting output.

- Normalized ADR toctree paths in the SSOT index and refreshed doc diagrams/formatting for
  consistency.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_docs.py](../../../../scripts/run/run_docs.py)
- [scripts/maintenance/classify_doc_changes.py](../../../../scripts/maintenance/classify_doc_changes.py)
- docs/ssot/guides/reference/runbook-registry.md
- docs/ssot/guides/reference/runbooks/08_MAINTENANCE_AND_SYNC.md
- docs/ssot/index.rst
- [packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/constants.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/identity.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/identity.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/\*.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands)
- docs/ (README/CONTRIBUTING/CHANGELOG formatting updates)
- docs/ssot (ADR/core/guides/planning diagram and formatting updates)

---

## Spec Delta

- Docs builds disable `html_copy_source` when estimated `_sources` path length exceeds platform
  limits (unless `--copy-source` is explicitly set).

- New CLI flag: `--copy-source/--no-copy-source`.
- Evidence assumptions log the default override decision when applied.
- DECP-2 CLI uses a shared `AGENT_ID_REQUIRED_MESSAGE` constant for missing agent ID errors.
- RUN-56F (`scripts.maintenance.classify_doc_changes`) classifies Markdown edits as format-only or
  content, emitting JSON/Markdown reports under `var/reports/docs/`.

- SSOT index ADR toctree points to concrete ADR files (including archived ADR-019 and ADR-037).
- Doc diagrams switched to Mermaid and code-block spacing normalized for style compliance.

---

## Risks

- `_sources` HTML content is not generated when the path-length guard triggers; use `--copy-source`
  or a shorter output path if the sources are required.

---

## Validation

- `python -m scripts.run.run_docs --evidence-tag creative_20260226_repo`
- `python -m scripts.run.run_policy --mode fast --evidence-tag creative_20260226_repo`
- `python -m scripts.run.run_doc_checks_fast --evidence-tag creative_20260226_repo`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
