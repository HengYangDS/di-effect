# Runbook: Environment Setup

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Runbooks Index](../README.md)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## Environment Setup

| ID      | Command                                                                                           | Purpose                                   | Outputs               | Notes                                                                                                                           |
| ------- | ------------------------------------------------------------------------------------------------- | ----------------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| ENV-00  | `python -m scripts.env.bootstrap_env --tool uv`                                                   | Print setup commands                      | stdout                | Use `--tool conda\|poetry\|pip\|all`; add `--apply` to execute. Optional: `--python`, `--venv-dir`, `--poetry-dir`.             |
| ENV-01  | `conda env create -f .config/tooling/conda/environment.yml`                                       | Create base dev env                       | conda env `di-effect` | Activate with `conda activate di-effect`.                                                                                       |
| ENV-02  | `uv venv var/venvs/dev`                                                                           | Create uv-managed venv                    | `var/venvs/dev/`      | Follow with `uv pip sync .config/requirements/requirements-dev.lock`.                                                           |
| ENV-03  | `uv pip sync .config/requirements/requirements-dev.lock`                                          | Sync dev deps via uv                      | venv site-packages    | Run inside `var/venvs/dev` or pass `--python`.                                                                                  |
| ENV-04  | `pip install -r .config/requirements/requirements-dev.txt`                                        | Baseline dev deps                         | venv site-packages    | Use when uv/conda are unavailable. Generated from pyproject SSOT (`tool.di_effect.dev_requirements`).                           |
| ENV-05  | `pip install -e packages/di-effect-dataeng[great_expectations]`                                   | Install Great Expectations adapter        | venv site-packages    | Optional data quality engine.                                                                                                   |
| ENV-06  | `pip install -e packages/di-effect-dataeng[soda]`                                                 | Install Soda Core adapter                 | venv site-packages    | Optional data quality engine.                                                                                                   |
| ENV-07  | `pip install -e packages/di-effect-governance[datahub]`                                           | Install DataHub governance adapter        | venv site-packages    | Requires DataHub for emit.                                                                                                      |
| ENV-08  | `pip install poetry`                                                                              | Install Poetry                            | venv site-packages    | Use when CI or local flows rely on Poetry.                                                                                      |
| ENV-09  | `poetry install --with dev`                                                                       | Install dev deps via Poetry               | project venv          | Run after ENV-08.                                                                                                               |
| ENV-10  | `pip install di-effect-core`                                                                      | Install core package                      | venv site-packages    | Use for consumer quick start.                                                                                                   |
| ENV-11  | `pip install di-effect-core[all]`                                                                 | Install core package with extras          | venv site-packages    | Optional capabilities.                                                                                                          |
| ENV-12  | `pip install -e packages/di-effect-core`                                                          | Editable core install                     | venv site-packages    | Run from repo root.                                                                                                             |
| ENV-13  | `pip install -e packages/di-effect-compat[immutables]`                                            | Install immutables fast path              | venv site-packages    | Optional MapBackend acceleration.                                                                                               |
| ENV-14  | `python -m venv var/venvs/dev`                                                                    | Create stdlib venv                        | `var/venvs/dev/`      | Activate before installing deps.                                                                                                |
| ENV-15  | `python -m pip install --upgrade pip`                                                             | Upgrade pip                               | venv site-packages    | Run inside the venv.                                                                                                            |
| ENV-17  | `pip install -r .config/requirements/requirements-optional-pydantic2.txt`                         | Install pydantic>=2 base optional deps    | venv site-packages    | Use ENV-18 when pydantic\<2 is required. Generated from pyproject (not SSOT).                                                   |
| ENV-17A | `pip install -r .config/requirements/requirements-optional-pydantic2-orchestration.txt`           | Install pydantic>=2 orchestration profile | venv site-packages    | Use a separate env from AI/LLM extras.                                                                                          |
| ENV-17B | `pip install -r .config/requirements/requirements-optional-pydantic2-governance.txt`              | Install pydantic>=2 governance profile    | venv site-packages    | Use a separate env from orchestration/AI extras.                                                                                |
| ENV-17C | `pip install -r .config/requirements/requirements-optional-pydantic2-db.txt`                      | Install pydantic>=2 db profile            | venv site-packages    | Use a separate env from orchestration/AI extras.                                                                                |
| ENV-17D | `pip install -r .config/requirements/requirements-optional-pydantic2-dataeng.txt`                 | Install pydantic>=2 dataeng profile       | venv site-packages    | Use a separate env from orchestration/AI extras. Rust may be required on Windows when dask-sql wheels are missing.              |
| ENV-18  | `pip install -r .config/requirements/requirements-optional-pydantic1.txt`                         | Install pydantic\<2 optional deps         | venv site-packages    | Use when pydantic2 is unavailable. Generated from pyproject (not SSOT).                                                         |
| ENV-19  | `python -m pip install pre-commit`                                                                | Install pre-commit                        | venv site-packages    | Optional tooling; pair with RUN-93/RUN-96.                                                                                      |
| ENV-20  | `winget install --id errata-ai.Vale -e --accept-package-agreements --accept-source-agreements`    | Install Vale CLI                          | system PATH           | macOS: `brew install vale`. Linux: install from the Vale release archive.                                                       |
| ENV-21  | `winget install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements` | Install Node.js LTS                       | system PATH           | macOS: `brew install node`. Linux: install Node from your distro or NodeSource; pin to `.node-version` (24) with nvm/fnm/volta. |

---

## Environment Flags (Selected)

- `DI_EFFECT_DEFAULT_HOST`: default host for client connections in examples/tools when
  service-specific envs are unset.
- `DI_EFFECT_DEFAULT_BIND_HOST`: default bind host for local servers when service-specific envs are
  unset.
- `DI_EFFECT_DEFAULT_PORT`: default port for local servers when service-specific envs are unset.
- `DI_EFFECT_DIFF_BASE`: base ref for `run_changed_tests.py`.
- `DI_EFFECT_POLICY_MODE`: override policy mode (`fast`, `full`, `scheduled`).
- `DI_EFFECT_POLICY_CHANGED_ONLY`: set `0` to force full policy gates in CI templates.
- `DI_EFFECT_POLICY_DOCS_CHANGED_ONLY`: limit markdown/doc checks to changed markdown files.
- `DI_EFFECT_POLICY_MYPY_CHANGED_ONLY`: limit mypy to changed package Python files.
- `DI_EFFECT_POLICY_CLI_CHANGED_ONLY`: limit CLI smoke/completions checks to changed CLI targets.
- `DI_EFFECT_MODULE_LAYOUT_FULL`: set `1` to force full module layout scans.
- `DI_EFFECT_TEST_WORKERS`: override test worker count in `run_tests` (integer or `auto`).
- `DI_EFFECT_TEST_DURATIONS`: override `pytest --durations` in `run_tests` (integer).
- `DI_EFFECT_COV_EPSILON`: override coverage epsilon tolerance for `run_tests` (float).
- `DI_EFFECT_TEST_ADDOPTS`: override pytest addopts in `run_tests` (set empty to disable).
- `DI_EFFECT_RUN_PIP_AUDIT_TIMEOUT`: override pip-audit socket timeout (seconds).
- `DI_EFFECT_RUN_PIP_AUDIT_CACHE_DIR`: override pip-audit HTTP cache directory.
- `RICH_DISABLE`: set to `1` to disable Rich console output (forces stdlib logging). Recommended for
  non-TTY capture/CI.
- `HTTP_PROXY`/`HTTPS_PROXY`/`NO_PROXY`: proxy settings for pip-audit HTTP calls.
- `DI_EFFECT_CLI_SMOKE_JOBS`: override CLI smoke parallelism in `check_cli_smoke`.
- `DI_EFFECT_CLI_SMOKE_TIMEOUT`: default timeout (seconds) per CLI invocation in `check_cli_smoke`.
- `DI_EFFECT_CLI_SMOKE_VERSION`: set `0` to skip `--version` checks in `check_cli_smoke`.
- `DI_EFFECT_LIKEC4`: enable LikeC4 Mermaid generation in CI templates (default off).
- `DI_EFFECT_LIKEC4_CLEAN`: set `0` to keep LikeC4 outputs between runs.
- `DI_EFFECT_LIKEC4_REQUIRED`: set `1` to fail when LikeC4 is enabled but Node/npm is missing.
- `DI_EFFECT_PROPERTY_TESTS`: enable property tests (default off).
- `DI_EFFECT_IT_REAL`: enable real connector integration (also gates E2E runs).
- `DI_EFFECT_IT_DUCKDB_PATH`: DuckDB path for integration tests.
- `DI_EFFECT_IT_DOLPHINDB_URL`: DolphinDB URL for E2E runs.
- `DI_EFFECT_IR_CAS_ROOT`: override CAS root for IR artifacts (default `var/artifacts/ir-cas`).
- IR emission is always on for compile/export paths; there is no mode toggle.
