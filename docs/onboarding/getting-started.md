# Getting Started

- **Last Updated**: 2026-03-03
- **Reference map**: [Docs Index](../README.md)

One-page setup for a new contributor cloning the repository on a clean machine.

---

## 1) Prerequisites

- Git (for clone/pull/push)
- Python 3.12 (recommended default dev version)
- `uv` (recommended) or `pip + venv`
- Node.js major version from [`.node-version`](../../.node-version) when running doc/schema checks

---

## 2) Clone and Enter Repo

```bash
git clone <your-gitlab-url>/di-effect.git
cd di-effect
```

---

## 3) Create Dev Environment (Recommended: uv + lockfile)

```bash
uv venv var/venvs/dev --python 3.12
uv pip sync .config/requirements/requirements-dev.lock
```

Optional dependency profiles (pick only what you need, and at most one pydantic2 profile per env):

```bash
uv pip install -r .config/requirements/requirements-optional-pydantic1.lock
# or:
uv pip install -r .config/requirements/requirements-optional-pydantic2.lock
```

Fallback when lockfiles are intentionally unavailable:

```bash
uv pip install -r .config/requirements/requirements-optional-pydantic1.txt
# or:
uv pip install -r .config/requirements/requirements-optional-pydantic2.txt
```

---

## 4) Alternative: pip + venv

```bash
python -m venv var/venvs/dev
# activate venv with your shell
python -m pip install --upgrade pip
python -m pip install -r .config/requirements/requirements-dev.lock
```

If lockfile is unavailable for your workflow, use:

```bash
python -m pip install -r .config/requirements/requirements-dev.txt
```

---

## 5) First Verification

```bash
python -m scripts.run.run_policy --mode fast
python -m scripts.run.run_tests --fast
```

---

## 6) Enable Local Guardrails (Recommended)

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

## 7) Daily Collaboration Loop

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

## 8) Proactive Auto-Hardening (Recommended)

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

## 9) Cross-Environment Reproducibility Notes

- Prefer lockfiles (`*.lock`) over floating `*.txt` in team workflows.
- Keep Node major aligned with [`.node-version`](../../.node-version) for Mermaid/Spectral checks.
- Keep local overrides in untracked file `.config/env/integration/.env.integration.local`.
- Keep local overrides in untracked file `.config/env/tools/.env.tools.local`.

For full command catalog and advanced workflows, see:

- [Runbook Registry](../ssot/guides/reference/05_RUNBOOK_REGISTRY.md)
- [Environment Setup Runbook](../ssot/guides/reference/05_RUNBOOK_REGISTRY.md#runbook-environment-setup)
