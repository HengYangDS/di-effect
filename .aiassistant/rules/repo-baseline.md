---
apply: always
---

# Repo Baseline

Canonical repo instructions live in [`AGENTS.md`](../../AGENTS.md). Use this rule as a thin adapter for AI Assistant,
not as an additional source of truth.

---

## Required baseline

- Read and follow [`AGENTS.md`](../../AGENTS.md) first.
- Treat [`docs/README.md`](../../docs/README.md), [`docs/adr/adr-index.md`](../../docs/adr/adr-index.md),
  and [`rules/README.md`](../../rules/README.md) as the authority order described there.
- If this checkout is the primary `dev` checkout and the task needs tracked repo changes, stop and
  create or reuse a linked `task/*` worktree first (`python -m scripts.git.create_task_worktree <task-id> --ide-apply --open-pycharm`).
- Treat branch roles as fixed contract, not convenience names: `task/*` and `integration/*` stay
  local-only, and only `submit/*` may be published for review. Use
  `python -m scripts.git.export_submit_branch task/<task-id> --push` for remote review and
  `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]` for
  local closure.
- Keep package boundaries intact. Extension-only behavior belongs in extension packages unless SSOT
  says otherwise.
- Prefer tracked runbooks and repo scripts over ad-hoc commands.
- Ignore generated or local-only state unless the task explicitly targets it: `.idea/`, `var/`,
  `.gitlab-ci-local/`, caches, build outputs.

---

## Working focus

- For code changes, prefer [`packages/`](../../packages/) sources (`packages/*/src`),
  [`scripts/`](../../scripts/README.md), [`tests/`](../../tests/),
  [`docs/`](../../docs/README.md), and [`tools/`](../../tools/README.md).
- When changing APIs or architecture contracts, update SSOT/ADR first.
- Do not treat vendor-specific roots such as `.codex/` or `.aiassistant/` as
  canonical repo truth.
