# Getting Started

- **Last Updated**: 2026-04-13
- **Reference map**: [Docs Index](../README.md)

One-page setup for a new contributor cloning the repository on a clean machine.

## Prerequisites

- Git (for clone/pull/push)
- One conda-compatible host env manager: `micromamba`, `mamba`, or `conda`
- A system Python interpreter for bootstrap-safe repo commands
- Node.js major version from [`.node-version`](../../.node-version) when running doc/schema checks

______________________________________________________________________

## Clone and Enter Repo

```bash
git clone <your-gitlab-url>/di-effect.git
cd di-effect
```

______________________________________________________________________

## Create Canonical Host Env

```bash
python -m scripts.env.manage_host_env apply
python -m scripts.env.manage_host_env doctor
```

The canonical host env contract lives in
[host_env.toml](../../.config/tooling/repo/host_env.toml) and
[environment.yml](../../.config/tooling/conda/environment.yml).
`environment.yml` seeds only the substrate env. `apply` performs the lock-first `dev` sync and
records the shared requirements proof used by `doctor`.
The repository no longer treats `.venv`, `venv`, or `var/venvs/dev` as canonical development
surfaces.

______________________________________________________________________

## Resolve Active Interpreter

```bash
python -m scripts.env.manage_host_env python --ensure
```

If you want plain `python` in your shell to point at the canonical env, activate `di-effect` with
your manager's standard activation command.
This command only ensures the canonical interpreter exists and prints its path. Use
`python -m scripts.env.manage_host_env apply` when you need full host-env convergence.

______________________________________________________________________

## Optional Profiles

Keep the shared host env on the baseline `dev` group.
Install optional pydantic profiles only in purpose-built non-shared envs, and use at most one
pydantic2 profile per env.

If the active host interpreter later drifts and `mdformat` / `pre_commit` disappear, repair it in
place:

```bash
python -m scripts.checks.check_dev_toolchain_runtime --repair
```

______________________________________________________________________

## First Verification

```bash
python -m scripts.run.run_policy --mode fast
python -m scripts.run.run_tests --fast
```

______________________________________________________________________

## Enable Local Guardrails (Recommended)

```bash
git config core.hooksPath .githooks
python -m pre_commit install
```

This also enables repo `pre-push` guardrails (collaboration hardening + fast local CI). Temporary
escape hatch for emergencies only:

```bash
DI_EFFECT_SKIP_PRE_PUSH=1 git push
```

Run all hooks before opening MR:

```bash
python -m pre_commit run --all-files --hook-stage manual --color always
```

______________________________________________________________________

## Daily Collaboration Loop

```bash
git checkout -b feature/<topic>
# code changes
python -m scripts.run.run_policy --mode fast
python -m scripts.run.run_tests --fast
git add -A
git commit -m "feat(scope): short summary"
git push -u origin feature/<topic>
```

Open MR to `dev`.

______________________________________________________________________

## Proactive Auto-Hardening (Recommended)

Run this command periodically (or before merge) to auto-discover and auto-fix common collaboration
drift:

```bash
python -m scripts.maintenance.harden_collaboration --apply --refresh-cli-metadata
```

For unattended daily maintenance cycles with evidence logging:

```bash
python -m scripts.maintenance.autonomous_evolve --profile daily --evidence-tag auto_daily
```

______________________________________________________________________

## Cross-Environment Reproducibility Notes

- Prefer lockfiles (`*.lock`) over floating `*.txt` in team workflows.
- Keep the canonical shared development baseline in the tracked host env rather than repo-local
  virtualenvs.
- Keep Node major aligned with [`.node-version`](../../.node-version) for Mermaid/Spectral checks.
- Keep local overrides in untracked file `.config/env/integration/.env.integration.local`, seeded
  from [`.env.integration.example`](../../.config/env/integration/.env.integration.example).
- Keep local overrides in untracked file `.config/env/tools/.env.tools.local`, seeded from
  [`.env.tools.example`](../../.config/env/tools/.env.tools.example).

For full command catalog and advanced workflows, see:

- [Runbook Registry](../guides/reference/runbook-registry.md)
- [Environment Setup Runbook](../guides/reference/runbook-registry.md#runbook-environment-setup)
