# Quick Start

This repository is a monorepo for the di-effect ecosystem packages. Reference map:
[ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md](ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md)
(Dao -> Fa -> Shu -> Yong)

## Installation (For Users)

If you want to **use** di-effect in your project (not develop it), see [INSTALL.md](INSTALL.md) for
installation options:

**Quick Install** (Git Reference):

```bash
pip install git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core
```

**Or** clone and install editable:

```bash
git clone ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git
cd di-effect
git checkout v0.3.0
pip install -e packages/di-effect-core
```

---

## Development Setup (For Contributors)

If you want to **develop** di-effect itself:

1. Clone the repo.
2. Pick an environment tool (pip/venv, uv, conda, or Poetry).
3. Install dev requirements.
4. Run the policy gate and tests.

Tip: use ENV-00 in `ssot/guides/reference/05_RUNBOOK_REGISTRY.md` to print the commands for
uv/conda/poetry.

---

## Setup (pip + venv)

- Create the venv: ENV-14.
- Activate the venv using your shell's standard activation command.
- Upgrade pip: ENV-15 (use `pip<24` on Python 3.6/3.7).
- Install dev deps: ENV-04.

Example:

```bash
python -m venv var/venvs/dev
# activate the venv before installing
python -m pip install --upgrade "pip<24"  # Python 3.6/3.7
python -m pip install --upgrade pip       # Python 3.8+
python -m pip install -r .config/requirements/requirements-dev.txt
```

Note: `.config/requirements/requirements-dev.txt` is generated from pyproject (SSOT); regenerate
with RUN-61.

---

## Setup (uv)

- Create the venv: ENV-02.
- Sync dev deps: ENV-03.
- Optional extras (additive): ENV-17 or ENV-18 (use uv's pip wrapper if needed).
- Lockfile refresh: RUN-72 (all lockfiles) or RUN-73 (optional only).

Example:

```bash
uv venv var/venvs/dev
uv pip sync .config/requirements/requirements-dev.lock
```

Optional dependencies are managed via the pydantic split requirement files (generated from
pyproject, not SSOT). Choose one group based on your pydantic version.

Optional dependency groups (pick one):

- .config/requirements/requirements-optional-pydantic1.txt: optional deps that remain on
  pydantic\<2.
- .config/requirements/requirements-optional-pydantic2.txt: pydantic>=2 base (AI/LLM stack).
- .config/requirements/requirements-optional-pydantic2-orchestration.txt: airflow/dagster/prefect
  (install in a separate env).
- .config/requirements/requirements-optional-pydantic2-governance.txt: datahub (install in a
  separate env).
- .config/requirements/requirements-optional-pydantic2-db.txt: dolphindb (install in a separate
  env).
- .config/requirements/requirements-optional-pydantic2-dataeng.txt: soda (install in a separate
  env).

If you need a version-agnostic validation path, use the auto adapters:

- Stdlib loader: `di_effect_stdlib.config.loaders.core.load_pydantic_any_model`
- Validators: `di_effect_validators.adapters.validate_pydantic_any`

Generate optional lockfiles: RUN-73.

---

## Setup (conda)

- Create the env: ENV-01.
- Activate the env (standard conda activation).
- Optional extras (inside the env): ENV-17 or ENV-18.

Example:

```bash
conda env create -f .config/tooling/conda/environment.yml
conda activate di-effect
```

---

## Setup (Poetry)

Poetry is optional and works best for a subset of packages. One approach is to create a local Poetry
project and add the packages you want as editable path dependencies. Use ENV-08 to install Poetry.
Once the project exists, use ENV-09 to install dev deps.

Example:

```bash
python -m pip install poetry
poetry new var/venvs/poetry-dev/di-effect-dev
cd var/venvs/poetry-dev/di-effect-dev
poetry env use 3.12  # tool.di_effect.python.default
poetry add --editable ../../../../packages/di-effect-core
poetry add --editable ../../../../packages/di-effect-compat
```

---

## Run Checks

See `ssot/guides/reference/05_RUNBOOK_REGISTRY.md` for exact commands.

- Policy gate: RUN-01
- Tests: RUN-10
- Format + lint + type-check: RUN-90/RUN-91/RUN-92

---

## Build Docs

See RUN-16 in the runbook for the canonical command.

Example:

```bash
python -m pip install -e "packages/di-effect-core[docs]"
python -m scripts.run.run_docs
```

Note: Documentation dependencies are declared in `packages/di-effect-core/pyproject.toml` under
`[project.optional-dependencies.docs]`.

---

## Explore Examples

See `ssot/guides/reference/05_RUNBOOK_REGISTRY.md` for exact commands.

- Core examples: RUN-20
- Data platform examples: RUN-21

---

## Next Pointers

- Architecture overview: ARCHITECTURE.md
- Design SSOT index: ssot/README.md
- Contribution guide: CONTRIBUTING.md
