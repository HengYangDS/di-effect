# di-effect

Monorepo for the di-effect ecosystem packages.

- **Last Updated**: 2026-03-25
- **Reference map**: [Docs Index](docs/README.md)

---

## Docs and Entry Points

- [docs/README.md](docs/README.md) - Documentation hub and role-based navigation
- [docs/onboarding/getting-started.md](docs/onboarding/getting-started.md) - One-page onboarding
  for new contributors
- [docs/onboarding/contributing.md](docs/onboarding/contributing.md) - Contribution workflow and
  local guardrails
- [docs/operations/ci-contract.md](docs/operations/ci-contract.md) - Local/hosted CI behavior
  contract
- [docs/operations/ci-checklist.md](docs/operations/ci-checklist.md) - CI execution steps and pass
  checklist
- [docs/README.md](docs/README.md) - Design SSOT index
- [docs/studies/README.md](docs/studies/README.md) - Research and exploratory documentation

---

## Installation

Use the Git remote and package index published for your environment. For a clean-machine contributor
setup, prefer [Getting Started](docs/onboarding/getting-started.md).

### Option 1: Git Reference

```bash
# Replace <git-host> and <group> with the remote your team actually uses.

# Install core package
pip install git+ssh://git@<git-host>/<group>/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core

# Install with extensions
pip install git+ssh://git@<git-host>/<group>/di-effect.git@v0.3.0#subdirectory=packages/di-effect-data
```

### Option 2: Clone + Editable Install

```bash
git clone ssh://git@<git-host>/<group>/di-effect.git
cd di-effect
git checkout v0.3.0

# Install packages in development mode
pip install -e packages/di-effect-core
pip install -e packages/di-effect-data
```

### Option 3: Package Index Mirror (if published)

```bash
pip install --index-url <your-package-index-url> di-effect-core==0.3.0
```

See [Getting Started](docs/onboarding/getting-started.md) for detailed installation and setup guidance.

---

## Quick Start

```python
import logging

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)


# Define services
class Database:
    def query(self, sql: str) -> str:
        return f"Result for: {sql}"


class UserService:
    def __init__(self, db: Inject[Database]):
        self.db = db

    def get_user(self, user_id: int) -> str:
        return self.db.query(f"SELECT * FROM users WHERE id={user_id}")


# Create injector and register services
injector = Injector()
injector.register(Database)
injector.register(UserService)

# Resolve and use
user_service = injector.resolve(UserService)
logger.info(user_service.get_user(1))
```

See [Code Examples](docs/guides/usage/code-examples.md) for more examples and patterns.

---

## Packages

### Core Runtime

- di-effect-core: Core runtime (Effect + DI).
- di-effect-compat: Backports and compatibility boundary.
- di-effect-stdlib: Optional utilities and helpers.
- di-effect-validators: Validation primitives and adapters.
- di-effect-fp: FP adapters (IO/State/Reader/Writer).
- di-effect-perf: Performance/resilience extensions (caching, retry, optimization).
- di-effect-async: Async helpers and scoped utilities.
- di-effect-observability: Logging, metrics, tracing.
- di-effect-test: Pytest fixtures and test helpers.

### Platform and Integrations

- di-effect-data: Pipeline DSL and metadata validation.
- di-effect-orchestration: Orchestration adapter contract.
- di-effect-cli: CLI helpers (rich/typer/tqdm).
- di-effect-text: Text helpers (inflection/humanize).
- di-effect-security: Security helpers (bcrypt/pyjwt/cryptography).
- di-effect-serialization: Serialization helpers (orjson/msgpack).
- di-effect-system: System helpers (filelock).
- di-effect-collections: Collection helpers (bidict).
- di-effect-web: Web integration helpers (request scope wrappers).
- di-effect-db: Database helpers (sessions + Postgres/MySQL/MSSQL/DolphinDB/Redis
  (protocol-compatible, e.g., Dragonfly)/DuckDB connectors).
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

See [docs/planning/ecosystem/eco-001-ecosystem-plan.md](docs/planning/ecosystem/eco-001-ecosystem-plan.md) for planned extension packages.

---

## Layout

- packages/: Python packages (src layout, hatchling).
- [docs/README.md](docs/README.md): Canonical architecture, design, operations, and planning documents.
- tests/: Test suites (unit, integration, e2e, property).
- [scripts/README.md](scripts/README.md): Repo tooling and automation (see [docs/guides/reference/runbook-registry.md](docs/guides/reference/runbook-registry.md)).
- [skills/README.md](skills/README.md): Tracked agent-agnostic skills (`SKILL.md`-based reusable workflows).
- [examples/README.md](examples/README.md): Minimal end-to-end examples (notebooks under examples/notebooks/).
- [rules/README.md](rules/README.md): Policy guardrails and guidelines.
- [tools/README.md](tools/README.md): Tool configs and docker-compose definitions (runtime state in `var/tools/`).
- var/: Runtime artifacts (artifacts/, cache/, data/, evidence/, reports/, tools/, tmp/, venvs/).
- sitecustomize.py: Runtime hook to route pycache/Hypothesis storage into `var/cache/`.

See [docs/guides/reference/repo-layout.md](docs/guides/reference/repo-layout.md) for the full layout and artifact policy.

---

## Compatibility

- Supported Python: 3.6-3.13 (tested on 3.6-3.13).
- Default dev Python: 3.12 (SSOT: `tool.di_effect.python.default`).
- Compatibility shims live in di-effect-compat; no re-exports.
  - Use `di_effect_compat.attrs`, `di_effect_compat.cache`, `di_effect_compat.contextlib`,
    `di_effect_compat.dispatch`, `di_effect_compat.resources`, `di_effect_compat.toml`,
    `di_effect_compat.zoneinfo` for stdlib/backport shims.
  - Direct modules: `di_effect_compat.map_backend`, `di_effect_compat.metadata`.

---

## Development

### Environment and Dependencies

- Conda environment: [`.config/tooling/conda/environment.yml`](.config/tooling/conda/environment.yml).
- Env bootstrap helper: `ENV-00` (see runbook for options).
- Dev deps bundle: `ENV-04` (SSOT: pyproject.toml `tool.di_effect.dev_requirements`).
- Recommended dev sync: `uv pip sync .config/requirements/requirements-dev.lock` (pinned, reproducible).
- Optional deps: [`.config/requirements/requirements-optional-pydantic1.txt`](.config/requirements/requirements-optional-pydantic1.txt) (pydantic\<2).
- Optional deps (pydantic>=2 base): [`.config/requirements/requirements-optional-pydantic2.txt`](.config/requirements/requirements-optional-pydantic2.txt).
- Optional deps (pydantic>=2 profiles, install in separate envs):
  [`.config/requirements/requirements-optional-pydantic2-orchestration.txt`](.config/requirements/requirements-optional-pydantic2-orchestration.txt),
  [`.config/requirements/requirements-optional-pydantic2-governance.txt`](.config/requirements/requirements-optional-pydantic2-governance.txt),
  [`.config/requirements/requirements-optional-pydantic2-db.txt`](.config/requirements/requirements-optional-pydantic2-db.txt),
  [`.config/requirements/requirements-optional-pydantic2-dataeng.txt`](.config/requirements/requirements-optional-pydantic2-dataeng.txt).
- Use `RUN-73` for optional lockfiles.
- uv lockfiles: [`.config/requirements/requirements-dev.lock`](.config/requirements/requirements-dev.lock) (plus optional lockfiles via `RUN-72`).
- Build a package: `RUN-97`.
- Install editable: `ENV-12`.
- Optional: install `immutables` for the fastest map backend (`ENV-13`; Windows may require Visual
  C++ Build Tools if no wheel exists).
- Integration env template: [`.config/env/integration/.env.integration.example`](.config/env/integration/.env.integration.example) (copy to the local `.env.integration.local` override or export vars; keep the local file untracked).

### Quality and Commands

- justfile shortcuts: `RUN-70` (policy), `RUN-71` (test), `RUN-72` (lock), `RUN-73` (lock-optional),
  `RUN-75..RUN-79` (check/lint/format/type-check).
- Policy gates: `RUN-01`.
- Policy gate details: `RUN-02..RUN-07` and `SSOT-15..SSOT-21` (see runbook for full list).
- Tests: `RUN-10`/`RUN-11`/`RUN-13`/`RUN-15`.
- Format + lint + type-check: `RUN-90`/`RUN-91`/`RUN-92` (or `just format` / `just lint`).
- Docs build (Sphinx): `RUN-16`.
- Examples + services: `RUN-20`/`RUN-21`/`RUN-23` (WSGI smoke: `RUN-22`).
- Maintenance: `RUN-50`/`RUN-51` (see runbook for dry-run variants).
- Integration stack + suite: `RUN-40`/`RUN-41`.
- Smoke scripts (env-gated): `RUN-24`/`RUN-25` (set `DI_EFFECT_SMOKE_ENABLE=1`).
- Run tox quality gates: `RUN-98`.

### Tooling and IDE

- Local full gate: `python -m scripts.run.run_ci_pipeline --mode full` (optional alias: `just ci`).
- CI templates: [`.config/ci/`](.config/ci/) (GitLab/GitHub + local CI template).
- Generate hosted CI files on demand:
  `python -m scripts.sync.sync_ci_templates --target github --force` or
  `python -m scripts.sync.sync_ci_templates --target gitlab --force`.
- Check hosted CI drift vs templates:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- Optional tooling configs: [`.config/tooling/README.md`](.config/tooling/README.md) and [`.pre-commit-config.yaml`](.pre-commit-config.yaml).
- Command registry: [docs/guides/reference/runbook-registry.md](docs/guides/reference/runbook-registry.md) (ENV/RUN/SSOT IDs +
  canonical CLI).
- IDE sync (PyCharm): `just ide-sync` updates the PyCharm settings tree under [`.config/ide/`](.config/ide/README.md); apply locally with
  `python -m scripts.run.run_ide_apply` (or `just ide-apply`, or
  `python -m scripts.sync.sync_ide_settings --ide-dir .idea`); check with `just ide-check`.
- Regenerate requirements (from pyproject), tooling, policy appendices: `RUN-61..RUN-64`.
- SSOT maintenance: update canonical docs via [docs/README.md](docs/README.md); use `SSOT-09` for count checks.

---

## Autonomous Workflow

- Run unattended maintenance and policy checks with `RUN-53`.
- Summarize and gate assumption defaults with `RUN-54`.
- Review `var/evidence/<tag>/assumptions.json` and `assumptions-summary.txt` for revisit items.

Example (daily):

```bash
python -m scripts.maintenance.autonomous_evolve --profile daily --evidence-tag auto_daily --fail-on-revisit
python -m scripts.maintenance.summarize_assumptions --path var/evidence --output var/artifacts/assumptions/summary.txt --fail-on-revisit
```

---

## Examples

- See [examples/README.md](examples/README.md) for a minimal pipeline-to-orchestration adapter flow.

See [docs/planning/ecosystem/eco-001-ecosystem-plan.md](docs/planning/ecosystem/eco-001-ecosystem-plan.md) for the ecosystem plan.
