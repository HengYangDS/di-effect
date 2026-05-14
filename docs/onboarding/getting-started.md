---
Status: stable
Date: 2026-04-14
---

# Getting Started

- **Last Updated**: 2026-04-23
- **Reference map**: [Docs Index](../README.md)

One-page setup for a new contributor cloning the repository on a clean machine.

## Prerequisites

- Git (for clone/pull/push)
- `pixi` on `PATH` (canonical host env authority)
- A system Python interpreter for bootstrap-safe repo commands
- Node.js major version from [`.node-version`](../../.node-version) when running doc/schema checks

If `pixi` is missing, install it first:

```bash
curl -fsSL https://pixi.sh/install.sh | bash
```

---

## Clone and Enter Repo

```bash
git clone <your-gitlab-url>/di-effect.git
cd di-effect
```

---

## Create Canonical Host Env

```bash
di-effect env apply
di-effect env doctor
```

The canonical host env contract lives in [host_env.toml](../../.config/tooling/repo/host_env.toml)
and [pixi.toml](../../pixi.toml) plus the tracked lock [pixi.lock](../../pixi.lock). `pixi`
materializes the host env under `.pixi/envs/di-effect` for the active worktree. `apply` replays the
locked pixi environment, performs the lock-first `dev` sync, and records the local requirements
proof used by `doctor`. It also writes the environment-local `bin/di-effect` command shim, so
`pixi shell -e di-effect` and IDE env PATHs resolve the public command plane. .pixi/ is a root-local
ignored tool materialization, not a `var/` artifact bucket. The repository no longer treats `.venv`,
`venv`, or `var/venvs/dev` as canonical development surfaces. Do not run `uv run`, `uv sync`,
`uv lock`, `uv add`, `uv remove`, or `uv venv` from repo root. Those commands treat the root
`pyproject.toml` as a uv project and materialize `.venv/` plus `uv.lock`. If `uv` is needed at root,
keep it to `uvx`, `uv tool`, or `uv pip ...`.

---

## Resolve Active Interpreter

```bash
di-effect env python --ensure
```

If you want plain `python` in your shell to point at the canonical env, activate the tracked pixi
environment with `pixi shell -e di-effect`. This command ensures the canonical interpreter exists,
syncs the locked `dev` requirements when the local proof is stale, and prints the interpreter path.
Use `di-effect env apply` when you want the full host-env status report in addition to convergence.
After `apply`, the same activated env also exposes the public `di-effect` command through its
environment-local shim.

After the canonical env is available, use the public `di-effect ...` command plane for repository
workflows.

---

## Optional Profiles

Keep the tracked host env on the baseline `dev` group. Install optional pydantic profiles only in
purpose-built non-shared envs, and use at most one pydantic2 profile per env.

If the active host interpreter drifts after setup and `mdformat` / `pre_commit` disappear, repair it
in place:

```bash
di-effect repo check runtime dev-toolchain --repair
```

---

## First Verification

```bash
di-effect policy run --mode fast --working-tree-scope
di-effect test run --fast
```

---

## Enable Local Guardrails (Recommended)

```bash
di-effect repo workspace setup-git
```

This wires the tracked `.githooks` suite, local prune defaults, and git maintenance registration. It
also enables repo `pre-push` guardrails (collaboration hardening + fast local CI). Branch-policy
break-glass keeps the push proof lane explicit; use the full skip only when the whole push lane must
be bypassed:

```bash
DI_EFFECT_HOOKS='push=strict/branch' git push
DI_EFFECT_HOOKS='push=skip' git push
```

Run all hooks before opening MR:

```bash
di-effect repo pre-commit run --all-files --hook-stage manual --color
```

---

## Daily Collaboration Loop

```bash
di-effect repo task-worktree create task/<topic>
cd <created-task-worktree>
# code changes
di-effect policy run --mode fast --working-tree-scope
di-effect test run --fast
git add -A
git commit -m "feat(scope): short summary"
di-effect repo task-branch export-submit task/<topic> --push
```

Open MR `submit/<topic> -> dev`.

---

## Proactive Auto-Hardening (Recommended)

Run these commands periodically (or before merge) to refresh collaboration evidence and inspect
opportunity drift:

```bash
di-effect repo governance report handoff-recovery
di-effect repo opportunity refactor-scan
```

For unattended daily maintenance cycles with evidence logging:

```bash
di-effect repo autonomy single-agent --profile daily --stage full --invocation-trigger scheduled --invocation-reason auto_daily --enable-opportunity-discovery --verify-mode fast
```

---

## Cross-Environment Reproducibility Notes

- Prefer lockfiles (`*.lock`) over floating `*.txt` in team workflows.
- Keep the canonical development baseline in the tracked host env rather than repo-local
  virtualenvs.
- Keep Node major aligned with [`.node-version`](../../.node-version) for Mermaid/Spectral checks.
- Keep local overrides in untracked file `.config/env/integration/.env.integration.local`, seeded
  from [`.env.integration.example`](../../.config/env/integration/.env.integration.example).
- Keep local overrides in untracked file `.config/env/tools/.env.tools.local`, seeded from
  [`.env.tools.example`](../../.config/env/tools/.env.tools.example).

For full command catalog and advanced workflows, see:

- [Runbook Registry](../guides/reference/runbook-registry.md)
- [Environment Setup Runbook][ref-1]

[ref-1]: ../guides/reference/runbook-registry.md#runbook-environment-setup
