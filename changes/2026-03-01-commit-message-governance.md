# Commit Message Governance for Agents and Humans

## Date

2026-03-01

---

## Summary

- Standardize commit subjects on Conventional Commits with optional DECP-2 task prefix.
- Add commit type metadata to DECP-2 tasks and commit templates.
- Enforce commit subject and MR title validation in CI.

---

## Impacted Modules

- `.githooks/commit-msg`
- `.config/tooling/agents/git.toml`
- `scripts/checks/check_commit_messages.py`
- `.gitlab-ci.yml`
- `docs/CONTRIBUTING.md`
- `docs/ssot/guides/reference/runbooks/09_MAKEFILE_AND_CI.md`
- `rules/agents/COORDINATION.md`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/message.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/commit/command.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/tasks.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/state/tasks.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/state/board.py`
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

## Migration Notes

- Enable repo git hooks with `python -m scripts.git.setup`.
- Ensure MR titles follow Conventional Commit format.
