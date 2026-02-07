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
- scripts/: Repo tooling and automation (see docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md).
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
- Command registry: `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md` (ENV/RUN/SSOT IDs + canonical CLI).
- Env bootstrap helper: ENV-00 (prints uv/conda/poetry commands; add `--apply` for non-activation steps).
- Optional deps: `requirements-optional.txt` is the full union; use
  `requirements-optional-pydantic1.txt` (pydantic<2) or
  `requirements-optional-pydantic2.txt` (pydantic>=2) with `make lock-optional`.
- Build a package: run `hatch build` inside a package directory.
- Install editable: `pip install -e packages/di-effect-core` (ENV-12).
- Sync SSOT snapshot: SSOT-10 (see runbook for `--dry-run --verbose-output`).
- Optional: install `immutables` for the fastest map backend (ENV-13; Windows may require Visual C++ Build Tools if no wheel exists).
- Optional deps bundle: `pip install -r requirements-optional.txt` (enables all optional paths across packages).
- Dev deps bundle: `pip install -r requirements-dev.txt` (aggregated from package dependencies + dev tools).
- Regenerate requirements/tooling/policy appendices: RUN-60..RUN-64.
- Policy gate details: RUN-02..RUN-07 and SSOT-15..SSOT-21 (see runbook for full list).
- Policy gates: RUN-01.
- Tests: RUN-10/RUN-11/RUN-13/RUN-15.
- Examples + services: RUN-20/RUN-21/RUN-23 (WSGI smoke: RUN-22).
- Benchmarks: RUN-30/RUN-31/RUN-32.
- Maintenance: RUN-50/RUN-51 (drop `--apply` for dry-run).
- Integration env template: `.env.integration.example` (copy to `.env` or export vars); local defaults: `.env.integration.local`.
- Integration stack + suite: RUN-40/RUN-41.
- Smoke scripts (env-gated): RUN-24/RUN-25 (set `DI_EFFECT_SMOKE_ENABLE=1`).
- Run tox quality gates: `tox` (matrix + lint + policy registry).
- Test deps: `pytest`, `pytest-asyncio`, `pytest-cov`, `pytest-xdist`, `pytest-timeout`, `faker` (optional synthetic data), and `allure-pytest` for Allure reports.

## Examples
- See `examples/README.md` for a minimal pipeline-to-orchestration adapter flow.

See `docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md` for the ecosystem plan.
