---
id: CHG-20260301-dev-master-sync-quality-trends
status: accepted
owner: unassigned
date: 2026-03-01
summary: Added GitLab CI pipeline to gate dev -> master sync on quality checks, compliance, and fast tests.
links:
  spec:
  decision:
ssot_refs: []
---

# Dev -> Master Sync and Quality Trend Gates

---

## Summary

- Added GitLab CI pipeline to gate dev -> master sync on quality checks, compliance, and fast tests.
- Added quality trend recorder for lint/doc/layout gates with artifact outputs.
- Removed legacy control-plane v2 compatibility shims to enforce core-only imports.
- Blocked deprecated markdownlint config names in markdown lint check.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.gitlab-ci.yml](../../../../.gitlab-ci.yml)
- [scripts/maintenance/record_quality_trends.py](../../../../scripts/maintenance/record_quality_trends.py)
- [scripts/git/fast_forward_master.py](../../../../scripts/git/fast_forward_master.py)
- [scripts/checks/check_markdown_lint.py](../../../../scripts/checks/check_markdown_lint.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/config.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/config.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/identity.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/identity.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/core/time.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/core/time.py)
- [$label](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/__init__.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/plan.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/plan.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/staging.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/staging.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/claims.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/diagnostics.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/runtime.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/runtime.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/io/lock.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/lock.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/board.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/board.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/claims.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/claims.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/events.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/events.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/presence.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/presence.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/score.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/score.py)
- [tests/unit/di_effect_cli/test_agents_core.py](../../../../tests/unit/di_effect_cli/test_agents_core.py)
- `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`
- `docs/ssot/guides/reference/code-quality-report.md`
- `docs/ssot/guides/reference/repo-layout.md`
- `docs/CONTRIBUTING.md`

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_compliance_report`
- `python -m scripts.sync.update_design_doc_counts`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
