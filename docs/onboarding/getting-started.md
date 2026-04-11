# Getting Started

- **Last Updated**: 2026-04-11
- **Reference map**: [Docs Index](../README.md)

One-page setup for a new contributor cloning the repository on a clean machine.

## Prerequisites

- Git
- One conda-compatible manager on `PATH`: `micromamba`, `mamba`, or `conda`
- One local Python launcher for stdlib-safe bootstrap entrypoints
- Node.js major version from [`.node-version`](../../.node-version) when running doc/schema checks

---

## Clone and Enter Repo

```bash
git clone <your-gitlab-url>/di-effect.git
cd di-effect
```

---

## Canonical Local Bootstrap

```bash
python -m scripts.ops.bootstrap_local_workspace apply
# PyCharm worktrees only:
# python -m scripts.ops.bootstrap_local_workspace apply --ide pycharm
HOST_PYTHON="$(python -m scripts.env.manage_host_env python --ensure)"
"$HOST_PYTHON" -m scripts.git.setup
```

What this does:

- Creates or reconciles the single canonical host dev environment: `di-effect`
- Pins the contributor baseline to Python `3.12`
- Installs locked dev dependencies from
  [requirements-dev.lock](../../.config/requirements/requirements-dev.lock)
- Verifies execution boundary, GitLab branch-governance posture, MCP/provider readiness, and AI IDE
  audit surfaces
- Keeps the core bootstrap IDE-neutral; PyCharm SDK + `.idea` sync happens only when you opt into
  `--ide pycharm` or the worktree already has local `.idea` state

If your shell does not support POSIX `$(...)` command substitution, activate `di-effect` with your
env manager or invoke the printed path directly.

---

## Canonical Daily Commands

```bash
HOST_PYTHON="$(python -m scripts.env.manage_host_env python --ensure)"
"$HOST_PYTHON" -m scripts.run.run_policy --mode fast
"$HOST_PYTHON" -m scripts.run.run_tests --fast
```

Use the same `HOST_PYTHON` pattern for repo-dependent Python commands when the shell is not already
running inside the canonical host env.

---

## Start Work In A Task Worktree

```bash
"$HOST_PYTHON" -m scripts.git.create_task_worktree <task-id>
# PyCharm users can add: --ide-apply --open-pycharm
cd ../di-effect-task-<task-id>
```

This creates or reuses `task/<task-id>`, keeps the primary checkout on `dev`, and runs workspace
doctor plus task-execution reconciliation automatically unless explicitly skipped.

---

## Branch and Review Flow

- Local execution happens only on `task/<task-id>`.
- Local proof happens only on `integration/dev`.
- Remote review happens only on `submit/<task-id>`.
- Never publish `task/*` or `integration/*`.

Remote review path:

```bash
"$HOST_PYTHON" -m scripts.git.export_submit_branch task/<task-id> --push
```

Open the merge request `submit/<task-id> -> dev`.

Local closeout path:

```bash
"$HOST_PYTHON" -m scripts.git.closeout_task_branch task/<task-id> --delete
```

---

## Compatibility Boundary

- The contributor host baseline is one env only: `di-effect` on Python `3.12`.
- Package/runtime compatibility for `Python 3.6+` is enforced separately by matrix checks and
  Docker/runtime boundaries. Do not create extra long-lived host dev baselines for that purpose.
- Docker remains the runtime/deploy boundary, not the default host development environment.
- Do not use `.venv`, `venv`, `var/venvs/dev`, or `var/venvs/poetry-dev` as the normal contributor
  baseline.

---

## Compatibility-Only Fallback

If you are debugging a constrained host or a special package-local workflow, print the legacy
compatibility recipes with:

```bash
python -m scripts.env.bootstrap_env --tool legacy
```

Those `uv` / `pip` / `poetry` recipes are compatibility surfaces, not the canonical contributor
bootstrap path.

---

## Next References

- [Contributing](contributing.md)
- [Runbook Registry](../guides/reference/runbook-registry.md)
- [IDE Tooling](../guides/reference/ide-tooling.md)
