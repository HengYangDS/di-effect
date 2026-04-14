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
- di-effect-stdlib (validators): Validation primitives and adapters.
- di-effect-core (collections.fp): FP adapters (IO/State/Reader/Writer).
- di-effect-core (dissolved): Performance/resilience extensions (caching, retry, optimization).
- di-effect-core (runtime.async_): Async helpers and scoped utilities.
- di-effect-observability: Logging, metrics, tracing.
- di-effect-test: Pytest fixtures and test helpers.

### Platform and Integrations

- di-effect-data: Pipeline DSL and metadata validation.
- di-effect-orchestration: Orchestration adapter contract.
- di-effect-cli: CLI helpers (rich/typer/tqdm).
- di-effect-stdlib (text): Text helpers (inflection/humanize).
- di-effect-security: Security helpers (bcrypt/pyjwt/cryptography).
- di-effect-stdlib (serialization): Serialization helpers (orjson/msgpack).
- di-effect-stdlib (sys_): System helpers (filelock).
- di-effect-stdlib (collections.bidict): Collection helpers (bidict).
- di-effect-core (runtime.invocation.web): Web integration helpers (request scope wrappers).
- di-effect-db: Database helpers (sessions + Postgres/MySQL/MSSQL/DolphinDB/Redis
  (protocol-compatible, e.g., Dragonfly)/DuckDB connectors).
- di-effect-cloud: Cloud environment helpers (credentials and regions).
- di-effect-orchestration (streaming): Streaming helpers (message scope + Kafka/RabbitMQ connectors).
- di-effect-data (distributed): Distributed compute helpers (Dask/Ray).
- di-effect-data (dataframe): Dataframe helpers (Pandas/Polars/Arrow IO).
- di-effect-orchestration (reactive): Reactive stream helpers (observables/backpressure).
- di-effect-orchestration (events): Event sourcing helpers (CQRS/event store).
- di-effect-orchestration (saga): Saga orchestration helpers (compensation).
- di-effect-data (dataeng): Data engineering helpers (assets, transforms, quality).
- di-effect-governance: Governance helpers (catalog/lineage).
- di-effect-ai: AI adapter helpers (prompts/tools).
- di-effect-core (runtime.invocation.api): API integration helpers (gRPC).

See [docs/planning/archive/eco-001-ecosystem-plan.md](docs/planning/archive/eco-001-ecosystem-plan.md) for planned extension packages.

---

## Layout

- [packages/](packages/): Python packages (src layout, hatchling).
- [docs/README.md](docs/README.md): Canonical architecture, design, operations, and planning documents.
- [tests/](tests/): Test suites (unit, integration, e2e, property).
- [scripts/README.md](scripts/README.md): Repo tooling and automation (see [docs/guides/reference/runbook-registry.md](docs/guides/reference/runbook-registry.md)).
- [skills/README.md](skills/README.md): Tracked agent-agnostic skills (`SKILL.md`-based reusable workflows).
- [examples/README.md](examples/README.md): Minimal end-to-end examples (notebooks under [examples/notebooks/](examples/notebooks/)).
- [rules/README.md](rules/README.md): Policy guardrails and guidelines.
- [tools/README.md](tools/README.md): Tool configs and docker-compose definitions (runtime state in `var/tools/`).
- var/: Runtime artifacts (artifacts/, cache/, data/, evidence/, reports/, tools/, tmp/, venvs/).
- [sitecustomize.py](sitecustomize.py): Runtime hook to route pycache/Hypothesis storage into
  `var/cache/`.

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

- Host env contract:
  [host_env.toml](.config/tooling/repo/host_env.toml) and
  [environment.yml](.config/tooling/conda/environment.yml) (substrate only; ENV-01 performs
  lock-first dependency sync and writes the shared readiness proof).
- Canonical host env bootstrap/apply: [ENV-01](docs/guides/reference/runbook-registry.md).
- Canonical interpreter discovery: [ENV-02](docs/guides/reference/runbook-registry.md).
- Dev deps bundle: [ENV-03](docs/guides/reference/runbook-registry.md) (lock-first) and
  [ENV-04](docs/guides/reference/runbook-registry.md) (floating fallback). SSOT:
  [`pyproject.toml`](pyproject.toml) `tool.di_effect.dev_requirements`.
- Optional deps: [`.config/requirements/requirements-optional-pydantic1.txt`](.config/requirements/requirements-optional-pydantic1.txt) (pydantic\<2).
- Optional deps (pydantic>=2 base): [`.config/requirements/requirements-optional-pydantic2.txt`](.config/requirements/requirements-optional-pydantic2.txt).
- Optional deps (pydantic>=2 profiles, install in separate envs):
  [`.config/requirements/requirements-optional-pydantic2-orchestration.txt`](.config/requirements/requirements-optional-pydantic2-orchestration.txt),
  [`.config/requirements/requirements-optional-pydantic2-governance.txt`](.config/requirements/requirements-optional-pydantic2-governance.txt),
  [`.config/requirements/requirements-optional-pydantic2-db.txt`](.config/requirements/requirements-optional-pydantic2-db.txt),
  [`.config/requirements/requirements-optional-pydantic2-dataeng.txt`](.config/requirements/requirements-optional-pydantic2-dataeng.txt).
- Use [RUN-73](docs/guides/reference/runbook-registry.md) for optional lockfiles.
- Dev lockfile:
  [`.config/requirements/requirements-dev.lock`](.config/requirements/requirements-dev.lock)
  (plus optional lockfiles via [RUN-72](docs/guides/reference/runbook-registry.md)).
- Build a package: [RUN-97](docs/guides/reference/runbook-registry.md).
- Install editable: [ENV-12](docs/guides/reference/runbook-registry.md).
- Optional: install `immutables` for the fastest map backend
  ([ENV-13](docs/guides/reference/runbook-registry.md); Windows may require Visual
  C++ Build Tools if no wheel exists).
- Integration env template: [`.config/env/integration/.env.integration.example`](.config/env/integration/.env.integration.example) (copy to the local `.env.integration.local` override or export vars; keep the local file untracked).

### Quality and Commands

- justfile shortcuts: [RUN-70](docs/guides/reference/runbook-registry.md) (policy),
  [RUN-71](docs/guides/reference/runbook-registry.md) (test),
  [RUN-72](docs/guides/reference/runbook-registry.md) (lock),
  [RUN-73](docs/guides/reference/runbook-registry.md) (lock-optional),
  [RUN-75](docs/guides/reference/runbook-registry.md) to
  [RUN-79](docs/guides/reference/runbook-registry.md) (check/lint/format/type-check).
- Policy gates: [RUN-01](docs/guides/reference/runbook-registry.md).
- Policy gate details: [RUN-02](docs/guides/reference/runbook-registry.md) to
  [RUN-07](docs/guides/reference/runbook-registry.md) and
  [SSOT-15](docs/guides/reference/runbook-registry.md) to
  [SSOT-21](docs/guides/reference/runbook-registry.md) (see runbook for full list).
- Tests: [RUN-10](docs/guides/reference/runbook-registry.md) /
  [RUN-11](docs/guides/reference/runbook-registry.md) /
  [RUN-13](docs/guides/reference/runbook-registry.md) /
  [RUN-15](docs/guides/reference/runbook-registry.md).
- Format + lint + type-check: [RUN-90](docs/guides/reference/runbook-registry.md) /
  [RUN-91](docs/guides/reference/runbook-registry.md) /
  [RUN-92](docs/guides/reference/runbook-registry.md) (or `just format` / `just lint`).
- Docs build (Sphinx): [RUN-16](docs/guides/reference/runbook-registry.md).
- Examples + services: [RUN-20](docs/guides/reference/runbook-registry.md) /
  [RUN-21](docs/guides/reference/runbook-registry.md) /
  [RUN-23](docs/guides/reference/runbook-registry.md) (WSGI smoke:
  [RUN-22](docs/guides/reference/runbook-registry.md)).
- Maintenance: [RUN-50](docs/guides/reference/runbook-registry.md) /
  [RUN-51](docs/guides/reference/runbook-registry.md) (see runbook for dry-run variants).
- Integration stack + suite: [RUN-40](docs/guides/reference/runbook-registry.md) /
  [RUN-41](docs/guides/reference/runbook-registry.md).
- Smoke scripts (env-gated): [RUN-24](docs/guides/reference/runbook-registry.md) /
  [RUN-25](docs/guides/reference/runbook-registry.md) (set `DI_EFFECT_SMOKE_ENABLE=1`).
- Run tox quality gates: [RUN-98](docs/guides/reference/runbook-registry.md).

### Tooling and IDE

- Local full gate: [`scripts/run/run_ci_pipeline.py`](scripts/run/run_ci_pipeline.py)
  (`python -m scripts.run.run_ci_pipeline --mode full`; optional alias: `just ci`).
- CI templates: [`.config/ci/README.md`](.config/ci/README.md) (GitLab/GitHub + local CI template).
- Generate hosted CI files on demand with
  [`scripts/sync/sync_ci_templates.py`](scripts/sync/sync_ci_templates.py):
  `python -m scripts.sync.sync_ci_templates --target github --force` or
  `python -m scripts.sync.sync_ci_templates --target gitlab --force`.
- Check hosted CI drift vs templates with
  [`scripts/sync/sync_ci_templates.py`](scripts/sync/sync_ci_templates.py):
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- Optional tooling configs: [`.config/tooling/README.md`](.config/tooling/README.md) and [`.pre-commit-config.yaml`](.pre-commit-config.yaml).
- Command registry: [docs/guides/reference/runbook-registry.md](docs/guides/reference/runbook-registry.md) (ENV/RUN/SSOT IDs +
  canonical CLI).
- IDE sync (PyCharm): `just ide-sync` updates the PyCharm settings tree under
  [`.config/ide/`](.config/ide/README.md); apply locally with
  [`scripts/run/run_ide_apply.py`](scripts/run/run_ide_apply.py) (or `just ide-apply`, or
  [`scripts/sync/sync_ide_settings.py`](scripts/sync/sync_ide_settings.py) with `--ide-dir .idea`);
  check with `just ide-check`.
- Regenerate requirements (from pyproject), tooling, policy appendices:
  [RUN-61](docs/guides/reference/runbook-registry.md) to
  [RUN-64](docs/guides/reference/runbook-registry.md).
- SSOT maintenance: update canonical docs via [docs/README.md](docs/README.md); use
  [SSOT-09](docs/guides/reference/runbook-registry.md) for count checks.

---

## Autonomous Workflow

- Run unattended maintenance and policy checks with
  [RUN-53](docs/guides/reference/runbook-registry.md).
- Summarize and gate assumption defaults with
  [RUN-54](docs/guides/reference/runbook-registry.md).
- Review `var/evidence/<tag>/assumptions.json` and `assumptions-summary.txt` for revisit items.

Example (daily):

```bash
python -m scripts.maintenance.autonomous_evolve --profile daily --evidence-tag auto_daily --fail-on-revisit
python -m scripts.maintenance.summarize_assumptions --path var/evidence --output var/artifacts/assumptions/summary.txt --fail-on-revisit
```

---

## Examples

- See [examples/README.md](examples/README.md) for a minimal pipeline-to-orchestration adapter flow.

See [docs/planning/archive/eco-001-ecosystem-plan.md](docs/planning/archive/eco-001-ecosystem-plan.md) for the ecosystem plan.
