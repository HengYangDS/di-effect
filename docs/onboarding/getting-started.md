# Getting Started

- **Last Updated**: 2026-03-03
- **Reference map**: [Docs Index](../README.md)

One-page setup for a new contributor cloning the repository on a clean machine.

## Prerequisites

- Git (for clone/pull/push)
- Python 3.12 (recommended default dev version)
- `uv` (recommended) or `pip + venv`
- Node.js major version from [`.node-version`](../../.node-version) when running doc/schema checks

---

## Clone and Enter Repo

```bash
git clone <your-gitlab-url>/di-effect.git
cd di-effect
```

---

## Create Dev Environment (Recommended: uv + lockfile)

```bash
uv venv var/venvs/dev --python 3.12
uv pip sync --python var/venvs/dev/bin/python .config/requirements/requirements-dev.lock
var/venvs/dev/bin/python -m scripts.checks.check_dev_toolchain_runtime
```

Lockfile: [requirements-dev.lock](../../.config/requirements/requirements-dev.lock).
On Windows, replace `var/venvs/dev/bin/python` with `var/venvs/dev/Scripts/python.exe`.

Optional dependency profiles (pick only what you need, and at most one pydantic2 profile per env):

```bash
uv pip install -r .config/requirements/requirements-optional-pydantic1.lock
# or:
uv pip install -r .config/requirements/requirements-optional-pydantic2.lock
```

Optional profile lockfiles:
[requirements-optional-pydantic1.lock](../../.config/requirements/requirements-optional-pydantic1.lock),
[requirements-optional-pydantic2.lock](../../.config/requirements/requirements-optional-pydantic2.lock).

Fallback when lockfiles are intentionally unavailable:

```bash
uv pip install -r .config/requirements/requirements-optional-pydantic1.txt
# or:
uv pip install -r .config/requirements/requirements-optional-pydantic2.txt
```

Fallback floating profiles:
[requirements-optional-pydantic1.txt](../../.config/requirements/requirements-optional-pydantic1.txt),
[requirements-optional-pydantic2.txt](../../.config/requirements/requirements-optional-pydantic2.txt).

---

## Alternative: pip + venv

```bash
python -m venv var/venvs/dev
var/venvs/dev/bin/python -m pip install --upgrade pip
var/venvs/dev/bin/python -m pip install -r .config/requirements/requirements-dev.lock
var/venvs/dev/bin/python -m scripts.checks.check_dev_toolchain_runtime
```

If lockfile is unavailable for your workflow, use:

```bash
var/venvs/dev/bin/python -m pip install -r .config/requirements/requirements-dev.txt
```

Fallback file: [requirements-dev.txt](../../.config/requirements/requirements-dev.txt).
On Windows, replace `var/venvs/dev/bin/python` with `var/venvs/dev/Scripts/python.exe`.

If the active interpreter later drifts and `mdformat` / `pre_commit` disappear, repair it in place:

```bash
python -m scripts.checks.check_dev_toolchain_runtime --repair
```

---

## First Verification

```bash
python -m scripts.run.run_policy --mode fast
python -m scripts.run.run_tests --fast
```

---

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

---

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

---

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

---

## Cross-Environment Reproducibility Notes

- Prefer lockfiles (`*.lock`) over floating `*.txt` in team workflows.
- Keep Node major aligned with [`.node-version`](../../.node-version) for Mermaid/Spectral checks.
- Keep local overrides in untracked file `.config/env/integration/.env.integration.local`, seeded
  from [`.env.integration.example`](../../.config/env/integration/.env.integration.example).
- Keep local overrides in untracked file `.config/env/tools/.env.tools.local`, seeded from
  [`.env.tools.example`](../../.config/env/tools/.env.tools.example).

For full command catalog and advanced workflows, see:

- [Runbook Registry](../guides/reference/runbook-registry.md)
- [Environment Setup Runbook](../guides/reference/runbook-registry.md#runbook-environment-setup)
