# Quick Start

This repository is a monorepo for the di-effect ecosystem packages.
Reference map: [ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md](ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Installation (For Users)

If you want to **use** di-effect in your project (not develop it), see
[INSTALL.md](INSTALL.md) for installation options:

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

______________________________________________________________________

______________________________________________________________________

## Development Setup (For Contributors)

If you want to **develop** di-effect itself:

1. Clone the repo.
1. Pick an environment tool (pip/venv, uv, conda, or Poetry).
1. Install dev requirements.
1. Run the policy gate and tests.

Tip: use ENV-00 in `ssot/guides/reference/05_RUNBOOK_REGISTRY.md` to print the
commands for uv/conda/poetry.

______________________________________________________________________

______________________________________________________________________

## Setup (pip + venv)

- Create the venv: ENV-14.
- Activate the venv using your shell's standard activation command.
- Upgrade pip: ENV-15.
- Install dev deps: ENV-04.

Example:

```bash
python -m venv var/venvs/dev
# activate the venv before installing
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Note: `requirements-dev.txt` is generated from pyproject (SSOT); regenerate with RUN-61.

______________________________________________________________________

______________________________________________________________________

## Setup (uv)

- Create the venv: ENV-02.
- Sync dev deps: ENV-03.
- Optional extras (additive): ENV-17 or ENV-18 (use uv's pip wrapper if needed).
- Lockfile refresh: RUN-72 (all lockfiles) or RUN-73 (optional only).

Example:

```bash
uv venv var/venvs/dev
uv pip sync requirements-dev.lock
```

Optional dependencies are managed via the pydantic split requirement files
(generated from pyproject, not SSOT). Choose one group based on your pydantic
version.

Optional dependency groups (pick one):

- requirements-optional-pydantic1.txt: optional deps that remain on pydantic\<2.
- requirements-optional-pydantic2.txt: deps that require pydantic>=2 (airflow,
  langchain, mcp, etc).

Generate optional lockfiles: RUN-73.

______________________________________________________________________

______________________________________________________________________

## Setup (conda)

- Create the env: ENV-01.
- Activate the env (standard conda activation).
- Optional extras (inside the env): ENV-17 or ENV-18.

Example:

```bash
conda env create -f environment.yml
conda activate di-effect
```

______________________________________________________________________

______________________________________________________________________

## Setup (Poetry)

Poetry is optional and works best for a subset of packages. One approach is to
create a local Poetry project and add the packages you want as editable path
dependencies. Use ENV-08 to install Poetry. Once the project exists, use ENV-09
to install dev deps.

Example:

```bash
python -m pip install poetry
poetry new var/venvs/poetry-dev/di-effect-dev
cd var/venvs/poetry-dev/di-effect-dev
poetry env use 3.12  # tool.di_effect.python.default
poetry add --editable ../../../../packages/di-effect-core
poetry add --editable ../../../../packages/di-effect-compat
```

______________________________________________________________________

______________________________________________________________________

## Run Checks

See `ssot/guides/reference/05_RUNBOOK_REGISTRY.md` for exact commands.

- Policy gate: RUN-01
- Tests: RUN-10
- Format + lint + type-check: RUN-90/RUN-91/RUN-92

______________________________________________________________________

______________________________________________________________________

## Build Docs

See RUN-16 in the runbook for the canonical command.

Example:

```bash
python -m pip install -e "packages/di-effect-core[docs]"
python -m scripts.run.run_docs
```

Note: Documentation dependencies are declared in `packages/di-effect-core/pyproject.toml` under `[project.optional-dependencies.docs]`.

______________________________________________________________________

______________________________________________________________________

## Explore Examples

See `ssot/guides/reference/05_RUNBOOK_REGISTRY.md` for exact commands.

- Core examples: RUN-20
- Data platform examples: RUN-21

______________________________________________________________________

______________________________________________________________________

## Next Pointers

- Architecture overview: ARCHITECTURE.md
- Design SSOT index: ssot/README.md
- Contribution guide: ../CONTRIBUTING.md
