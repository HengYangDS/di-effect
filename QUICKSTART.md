# Quick Start

This repository is a monorepo for the di-effect ecosystem packages.

## Getting Started

1) Clone the repo.
2) Pick an environment tool (pip/venv, uv, conda, or Poetry).
3) Install dev requirements.
4) Run the policy gate and tests.

Tip: use ENV-00 in `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md` to print the commands for uv/conda/poetry.

## Setup (pip + venv)

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

## Setup (uv)

```bash
uv venv .venv
uv pip sync requirements.lock
```

Optional extras (additive):

```bash
uv pip install -r requirements-optional-pydantic2.txt
# or: uv pip install -r requirements-optional-pydantic1.txt
```

To regenerate the lockfile (defaults to your current Python version):

```bash
uv pip compile requirements-dev.txt -o requirements.lock
```

Optional dependencies are still managed via requirements-optional.txt when you
need full optional coverage. If you want a separate optional lockfile, compile
requirements-optional.txt on a compatible Python version.

Optional dependency groups:

- requirements-optional-pydantic1.txt: optional deps that remain on pydantic<2.
- requirements-optional-pydantic2.txt: deps that require pydantic>=2 (airflow,
  langchain, mcp, etc).

Generate optional lockfiles:

```bash
make lock-optional
```

## Setup (conda)

```bash
conda env create -f environment.yml
conda activate di-effect
```

Optional extras (inside the env):

```bash
python -m pip install -r requirements-optional-pydantic2.txt
# or: python -m pip install -r requirements-optional-pydantic1.txt
```

## Setup (Poetry)

Poetry is optional and works best for a subset of packages. One approach is to
create a local Poetry project and add the packages you want as editable path
dependencies.

```bash
poetry new di-effect-dev
cd di-effect-dev
poetry env use 3.11
poetry add --editable ../di-effect/packages/di-effect-core
poetry add --editable ../di-effect/packages/di-effect-compat
```

## Run Checks

See `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md` for exact commands.
- Policy gate: RUN-01
- Tests: RUN-10

## Explore Examples

See `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md` for exact commands.
- Core examples: RUN-20
- Data platform examples: RUN-21

## Next Pointers

- Architecture overview: ARCHITECTURE.md
- Design SSOT index: docs/ssot/README.md
- Contribution guide: CONTRIBUTING.md
