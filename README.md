# di-effect

Monorepo for the di-effect ecosystem packages.

## Docs and Entry Points
- QUICKSTART.md
- ARCHITECTURE.md
- docs/ssot/README.md (design SSOT index)
- CONTRIBUTING.md
- SECURITY.md

## Packages
- di-effect-core: Core runtime (Effect + DI).
- di-effect-compat: Backports and backend shims.
- di-effect-stdlib: Optional utilities and helpers.
- di-effect-validators: Validation primitives and adapters.
- di-effect-fp: FP adapters (IO/State/Reader/Writer).
- di-effect-data: Pipeline DSL and metadata validation.
- di-effect-perf: Performance/resilience extensions (caching, retry, optimization).
- di-effect-async: Async helpers and scoped utilities.
- di-effect-observability: Logging, metrics, tracing.
- di-effect-test: Pytest fixtures and test helpers.
- di-effect-orchestration: Orchestration adapter contract.
- di-effect-cli: CLI helpers (rich/typer/tqdm).
- di-effect-text: Text helpers (inflection/humanize).
- di-effect-security: Security helpers (bcrypt/pyjwt/cryptography).
- di-effect-serialization: Serialization helpers (orjson/msgpack).
- di-effect-system: System helpers (filelock).
- di-effect-collections: Collection helpers (bidict).
- di-effect-web: Web integration helpers (request scope wrappers).
- di-effect-db: Database helpers (sessions + Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors).
- di-effect-cloud: Cloud environment helpers (credentials and regions).
- di-effect-stream: Streaming helpers (message scope + Kafka/RabbitMQ connectors).
- di-effect-distributed: Distributed compute helpers (Dask/Ray).
- di-effect-dataframe: Dataframe helpers (Pandas/Polars/Arrow IO).
- di-effect-reactive: Reactive stream helpers (observables/backpressure).
- di-effect-events: Event sourcing helpers (CQRS/event store).
- di-effect-saga: Saga orchestration helpers (compensation).
- di-effect-dataeng: Data engineering helpers (assets, transforms, quality).
- di-effect-governance: Governance helpers (catalog/lineage).
- di-effect-ai: AI adapter helpers (prompts/tools).
- di-effect-api: API integration helpers (gRPC).

See `docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md` for planned extension packages.

## Layout
- packages/: Python packages (src layout, hatchling).
- docs/: Architecture and design documents.
- docs/ssot/: Final design SSOT snapshot (core, ADRs, guides).
- scripts/: Repo tooling and automation.
- examples/: Minimal end-to-end examples.
- tools/: Tool configs and docker-compose definitions.
- var/: Runtime artifacts (artifacts/, cache/, data/, reports/, tools/, tmp/).

## Compatibility
- Supported Python: 3.6+ (tested on 3.6-3.13).
- Compatibility shims live in di-effect-compat; no re-exports.
  - Use `di_effect_compat.patches` for attrs/cache/contextlib/dispatch/resources/tomllib/zoneinfo/cached_property.
  - Direct modules: `di_effect_compat.map_backend`, `di_effect_compat.constants`, `di_effect_compat.metadata`.

## Development
- Makefile shortcuts: `make policy`, `make test`, `make lock`.
- Conda environment: `environment.yml`.
- uv lockfile: `requirements.lock` (regenerate with `make lock`).
- CI templates: `.ci/` (GitLab/GitHub/Makefile).
- Optional tooling configs: `.config/` (pre-commit).
- Env bootstrap helper: `python scripts/env/bootstrap_env.py --tool uv` (prints commands for uv/conda/poetry; add `--apply` to run non-activation steps).
- Optional deps: `requirements-optional.txt` is the full union; use
  `requirements-optional-pydantic1.txt` (pydantic<2) or
  `requirements-optional-pydantic2.txt` (pydantic>=2) with `make lock-optional`.
- Build a package: run `hatch build` inside a package directory.
- Install editable: `pip install -e packages/di-effect-core`.
- Sync SSOT snapshot: `python scripts/sync/sync_ssot.py` (use `--dry-run --verbose-output` for a preview).
- Optional: install `immutables` for the fastest map backend (Windows may require Visual C++ Build Tools if no wheel exists).
- Optional deps bundle: `pip install -r requirements-optional.txt` (enables all optional paths across packages).
- Dev deps bundle: `pip install -r requirements-dev.txt` (aggregated from package dependencies + dev tools).
- Regenerate optional deps list: `python scripts/generate/generate_optional_requirements.py` (SSOT from package pyprojects; internal packages excluded unless `--include-internal`).
- Regenerate dev deps list: `python scripts/generate/generate_dev_requirements.py` (SSOT from package pyprojects + dev tools).
- Sync tooling lists: `python scripts/sync/sync_tooling_lists.py` (SSOT for pytest/cov/mypy/isort/ruff package lists).
- Check dependency consistency: `python scripts/checks/check_dependency_consistency.py`.
- Check package metadata consistency: `python scripts/checks/check_package_metadata.py`.
- Check optional deps usage: `python scripts/checks/check_optional_dependencies.py`.
- Check tier dependency boundaries: `python scripts/checks/check_tier_dependencies.py`.
- Check internal imports vs declared deps: `python scripts/checks/check_internal_imports.py`.
- Check for UTF-8 BOMs: `python scripts/checks/check_bom.py`.
- Run all policy gates: `python scripts/run/run_policy.py`.
- Run examples: `python scripts/run/run_examples.py` (add `--verbose-output` to print PYTHONPATH).
- Run data platform examples: `python scripts/run/run_data_platform_examples.py` (add `--include-e2e` for the E2E flow).
- Run tests: `python scripts/run/run_tests.py` (syncs policy registry/docs first; reports under `var/reports/tests/`; pass extra pytest args after `--pytest-args`, or use `--skip-registry-sync` to skip).
- Run test matrix (3.6-3.13): `python scripts/run/run_matrix_tests.py` (logs in `var/reports/tests/matrix/`).
- Allure HTML report: `python scripts/run/run_tests.py --allure --allure-single-file` (single-file output at `var/reports/tests/allure-report/index.html`).
- Run tox quality gates: `tox` (matrix + lint + policy registry).
- Run benchmarks: `python scripts/benchmarks/run_benchmarks.py` (writes `var/benchmarks/benchmark_results.json`).
- Compare benchmarks: `python scripts/benchmarks/compare_benchmarks.py var/benchmarks/benchmark_results.json benchmarks/baseline.json --fail`.
- Clean legacy artifacts: `python scripts/maintenance/clean_artifacts.py` (dry-run) or `python scripts/maintenance/clean_artifacts.py --apply` (add `--include-tools` or `--include-var` to remove tool state and `var/` artifacts).
- Normalize var layout: `python scripts/maintenance/normalize_var_layout.py` (add `--apply` to move legacy outputs).
- Integration env template: `.env.integration.example` (copy to `.env` or export vars); local defaults: `.env.integration.local`.
- Integration stack: `python scripts/run/run_integration_stack.py up --profile heavy` (includes MSSQL/DolphinDB).
- Integration suite: `python scripts/run/run_integration_suite.py` (brings stack up, waits, runs connector tests).
- Live smoke scripts (env-gated): `python scripts/smoke/smoke_dataframe_io.py`, `python scripts/smoke/smoke_connectors.py` (set `DI_EFFECT_SMOKE_ENABLE=1`).
- Test deps: `pytest`, `pytest-asyncio`, `pytest-cov`, `pytest-xdist`, `pytest-timeout`, `faker` (optional synthetic data), and `allure-pytest` for Allure reports.

## Examples
- See `examples/README.md` for a minimal pipeline-to-orchestration adapter flow.

See `docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md` for the ecosystem plan.
