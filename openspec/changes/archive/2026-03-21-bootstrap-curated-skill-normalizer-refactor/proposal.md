---
id: CHG-20260321-bootstrap-curated-skill-normalizer-refactor
status: accepted
owner: codex
date: 2026-03-21
summary: Deduplicate curated skill-name parsing paths in workspace bootstrap.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - scripts/ops/bootstrap_agentic_team_workspace.py
---

# Bootstrap Curated Skill Normalizer Refactor

---

## Summary

Added `_normalize_skill_name_rows` and reused it for both curated-skill file loading and CSV parsing
in `bootstrap_agentic_team_workspace.py`.

---

## Why

File-based and CSV-based curated skill parsing repeated trim/filter logic with minor differences. A
shared normalizer keeps behavior aligned and reduces maintenance drift.

---

## Impacted Modules

- [scripts/ops/bootstrap_agentic_team_workspace.py](../../../../scripts/ops/bootstrap_agentic_team_workspace.py)

---

## Spec Delta

No behavior change intended. CSV parsing still ignores blanks; file parsing still ignores blank
lines and comment lines.

---

## Risks

1. Parser normalization changes could unintentionally include/exclude one skill token.

---

## Validation

1. `python -m pytest tests/unit/scripts/test_bootstrap_agentic_team_workspace.py --no-cov`
1. `python -m scripts.run.run_doc_checks_fast`
1. `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

1. Restore dedicated parsing loops in `_read_skill_names_from_file` and `_parse_csv_skills`.
1. Remove `_normalize_skill_name_rows`.

---

## Migration Notes

No migration required; this is parsing-logic deduplication only.

---

## Evidence

- [scripts/ops/bootstrap_agentic_team_workspace.py](../../../../scripts/ops/bootstrap_agentic_team_workspace.py)
