# Contributing

Thanks for contributing to di-effect!

## Branching

- master: release and stable integration
- dev: active development work

Open merge requests from feature branches into dev, then merge dev into master
for releases.

## Development Setup

Use ENV-00 in `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md` to print uv/conda/poetry setup commands.

### pip + venv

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

### uv

```bash
uv venv .venv
uv pip sync requirements.lock
```

Optional extras (additive):

```bash
uv pip install -r requirements-optional-pydantic2.txt
# or: uv pip install -r requirements-optional-pydantic1.txt
```

To refresh the lockfile:

```bash
uv pip compile requirements-dev.txt -o requirements.lock
```

Optional groups (pydantic split):

- requirements-optional-pydantic1.txt
- requirements-optional-pydantic2.txt

Generate optional lockfiles:

```bash
make lock-optional
```

### conda

```bash
conda env create -f environment.yml
conda activate di-effect
```

Optional extras (inside the env):

```bash
python -m pip install -r requirements-optional-pydantic2.txt
# or: python -m pip install -r requirements-optional-pydantic1.txt
```

### Poetry (optional)

Poetry is optional and best suited for a subset of packages. Create a local
Poetry project and add packages as editable path dependencies.

```bash
poetry new di-effect-dev
cd di-effect-dev
poetry env use 3.11
poetry add --editable ../di-effect/packages/di-effect-core
```

## Required Checks

Run these before opening a merge request:

See `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md` for exact commands.
- Policy gate: RUN-01
- Tests: RUN-10

## Documentation

- SSOT lives in docs/ssot. Update the registry and counts as required.
- Follow the design style guide: docs/ssot/guides/design/01_DESIGN_STYLE_GUIDE.md

## Requirements Files

- requirements-dev.txt and requirements-optional.txt are auto-generated.
- Update via RUN-61 (dev requirements) and RUN-60 (optional requirements).

## Tips

- Prefer di_effect_compat.patches for cross-version shims.
- Keep Python 3.6 compatibility in mind when adding syntax or dependencies.
- Keep commit messages concise and action-oriented.
