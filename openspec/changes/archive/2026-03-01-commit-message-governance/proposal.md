---
id: CHG-20260301-commit-message-governance
status: accepted
owner: unassigned
date: 2026-03-01
summary: Standardize commit subjects on Conventional Commits with optional legacy control-plane v2 task prefix.
links:
  spec:
  decision:
ssot_refs: []
---

# Commit Message Governance for Agents and Humans

---

## Summary

- Standardize commit subjects on Conventional Commits with optional legacy control-plane v2 task prefix.
- Add commit type metadata to legacy control-plane v2 tasks and commit templates.
- Enforce commit subject and MR title validation in CI.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.githooks/commit-msg](../../../../.githooks/commit-msg)
- [.config/tooling/agents/git.toml](../../../../.config/tooling/agents/git.toml)
- [scripts/checks/check_commit_messages.py](../../../../scripts/checks/check_commit_messages.py)
- [.gitlab-ci.yml](../../../../.gitlab-ci.yml)
- `docs/CONTRIBUTING.md`
- `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`
- [rules/agents/coordination.md](../../../../rules/agents/coordination.md)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py)
- [packages/di-effect-cli/src/di_effect_cli/agents/state/board.py](../../../../packages/di-effect-cli/src/di_effect_cli/agents/state/board.py)
- `scripts/agents/cli.py`

---

## Spec Delta

- None.

---

## Risks

- Stricter commit message validation may block contributors until hooks/CI are enabled.

---

## Validation

- `python -m scripts.checks.check_commit_messages`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Enable repo git hooks with `python -m scripts.git.setup`.
- Ensure MR titles follow Conventional Commit format.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
