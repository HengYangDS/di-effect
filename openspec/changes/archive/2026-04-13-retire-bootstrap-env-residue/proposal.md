# Proposal: Retire Bootstrap Env Residue

______________________________________________________________________

## Why

The repository no longer treats `python -m scripts.env.bootstrap_env` as the canonical onboarding
or repair path. After host-env convergence, the tracked local environment authority is already
singular:

- `python -m scripts.env.manage_host_env`
- `python -m di_effect_cli.doctor env install`
- [`.config/tooling/repo/host_env.toml`](../../../../.config/tooling/repo/host_env.toml)
- [`.config/tooling/conda/environment.yml`](../../../../.config/tooling/conda/environment.yml)

Keeping `bootstrap_env.py` alive still preserves the old recipe-printer worldview (`pip`, `uv`,
`conda`, `poetry`) and therefore keeps a parallel environment narrative inside the repo.

That violates SSOT and DRY. Once the canonical host env is singular, a second bootstrap surface is
not a convenience layer. It is residue.

______________________________________________________________________

## What Changes

In scope:

- Remove `scripts.env.bootstrap_env` and `tests/unit/scripts/test_bootstrap_env.py`.
- Rename this OpenSpec change so it describes retirement rather than preservation.
- Remove active release-note and lint-baseline residue tied to the retired script.
- Record under `kernel` that tracked local bootstrap surfaces are singular and no longer include a
  parallel bootstrap recipe printer.

Out of scope:

- Replacing the canonical host env with `pixi` in this slice.
- Redesigning `manage_host_env.py` or `install_requirements.py`.
- Rewriting archived historical change artifacts.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: change=repo kernel MUST keep local environment bootstrap singular so tracked surfaces
  do not preserve retired parallel recipe printers; subject=local-env-bootstrap; reuse=reuse;
  facet:lifecycle=runtime;
  facet:surface=cli; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/env/bootstrap_env.py`
  - `tests/unit/scripts/test_bootstrap_env.py`
  - `rules/lint/baselines/ruff-strict-baseline.json`
  - `docs/operations/release/CHANGELOG.md`
  - `docs/planning/ecosystem/eco-006-modern-tooling-replacement-matrix.md`
  - `docs/planning/ecosystem/ecosystem-plan/eco-019-open-decisions.md`
  - `docs/planning/ecosystem/ecosystem-plan/eco-020-next-actions.md`

- Interfaces, migrations, or operational risks:

  - Operators that still invoke `python -m scripts.env.bootstrap_env` must switch to the canonical
    host-env surfaces.
  - The repo no longer preserves recipe-printer compatibility for repo-local `venv` / Poetry
    bootstrap workflows.
