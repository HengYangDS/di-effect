# di-effect

Monorepo for the di-effect ecosystem packages.

- **Last Updated**: 2026-06-09
- **Reference map**: [Docs Index](docs/README.md)

---

## Docs and Entry Points

- [README.md](README.md) - GitLab project overview and repository entrypoint
- [LICENSE](LICENSE) - Apache 2.0 license text
- [CHANGELOG.md](CHANGELOG.md) - Project-level release history recognized by GitLab
- [CONTRIBUTING.md](CONTRIBUTING.md) - Project-level contribution guide recognized by GitLab
- [.gitlab-ci.yml](.gitlab-ci.yml) - GitLab CI/CD pipeline configuration generated from the tracked
  CI template
- [docs/README.md](docs/README.md) - Documentation hub and role-based navigation
- [docs/guides/onboarding/getting-started.md](docs/guides/onboarding/getting-started.md) - One-page
  onboarding for new contributors
- [docs/operations/release/README.md](docs/operations/release/README.md) - Release workflow and
  GitLab release publishing guide
- [docs/operations/ci-contract.md](docs/operations/ci-contract.md) - Local/hosted CI behavior
  contract
- [docs/operations/ci-checklist.md](docs/operations/ci-checklist.md) - CI execution steps and pass
  checklist
- [docs/guides/README.md](docs/guides/README.md) - Guide index for usage, reference, design, and
  operations-facing conventions
- [docs/studies/README.md](docs/studies/README.md) - Research and exploratory documentation

---

## Installation

Use the Git remote and package index published for your environment. For a clean-machine contributor
setup, prefer [Getting Started](docs/guides/onboarding/getting-started.md).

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

See [Getting Started](docs/guides/onboarding/getting-started.md) for detailed installation and setup
guidance.

---

## Quick Start

```python
import logging

from di_effect_core.injector.variants.core import Injector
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

Canonical package topology lives in
[`package_metadata.toml`](.config/tooling/repo/package_metadata.toml) and
[ADR-041][adr-package-ontology].

### Shared

- di-effect-core: Kernel semantics and canonical shared host.
- di-effect-stdlib: Generic utility substrate for config, io, text, validation, and parallel
  helpers.
- di-effect-contracts: Provider-neutral declarations, schemas, manifests, registries, and event
  envelopes.
- di-effect-surface: Shared invocation and transport surfaces.
- di-effect-adapters: Provider-specific backend bindings, SQL execution, sessions, and other
  integration adapters.
- di-effect-test: Shared proof and test support.

### System

- di-effect-governance: Repository governance semantics, chronicle, lineage, and policy meaning.
- di-effect-cli: Local human and agent interaction surface for the repository system.
- di-effect-tooling: Automation, packaging, docsops, checks, and quality operations.

### Capability

- di-effect-ai: Agentic and model-integrated semantics.
- di-effect-data: Data-domain runtime and transforms.
- di-effect-observability: Metrics, tracing, and runtime observation.
- di-effect-orchestration: Workflow execution, messaging, reactive flows, saga, and replay
  semantics.
- di-effect-security: Security controls and crypto integrations.

See [docs/planning/archive/ecosystem/eco-001-ecosystem-plan.md][planning-ecosystem-archive] for
historical extension planning residue.

---

## Layout

- [.config/README.md](.config/README.md): Root-externalized templates and non-runtime tooling
  config.
- [docs/README.md](docs/README.md): Canonical architecture, design, operations, and planning
  documents.
- [openspec/README.md](openspec/README.md): Change proposals and live capability specs.
- [packages/README.md](packages/README.md): Python packages and package-local placement rules.
- [system/README.md](system/README.md): Governance kernel source surfaces (`tao`, routing, schemas).
- [tests/README.md](tests/README.md): Test lanes, fixtures, and proof-output routing.
- [docs/guides/reference/runbook-registry.md][runbook-registry]: Public `di-effect ...`
  command-plane runbooks and automation entrypoints.
- [skills/README.md](skills/README.md): Tracked agent-agnostic skills (`SKILL.md`-based reusable
  workflows).
- [examples/README.md](examples/README.md): Minimal end-to-end examples (notebooks under
  [examples/core/notebooks/](examples/core/notebooks)).
- [rules/README.md](rules/README.md): Policy guardrails and guidelines.
- [tools/README.md](tools/README.md): Tool configs and docker-compose definitions (runtime state in
  `var/tools/`).
- `var/`: Runtime artifacts and local state. See
  [Var Canonical Layout](docs/guides/reference/repo-layout.md#var-canonical-layout).
- [sitecustomize.py](sitecustomize.py): Runtime hook to route pycache/Hypothesis storage into
  `var/cache/`.

See [docs/guides/reference/repo-layout.md](docs/guides/reference/repo-layout.md) for the full layout
and artifact policy.

---

## GitLab Project Surface

GitLab should see a complete repository surface from root files:

- README: [README.md](README.md)
- License: [LICENSE](LICENSE)
- CI/CD configuration: [.gitlab-ci.yml](.gitlab-ci.yml)
- Changelog: [CHANGELOG.md](CHANGELOG.md)
- Contributing guidelines: [CONTRIBUTING.md](CONTRIBUTING.md)

The project Wiki is maintained as the GitLab Wiki home page and should point back to these root
surfaces plus the [Docs Index](docs/README.md). Treat the Wiki as a navigational projection, not as
a second documentation authority.

---

## Compatibility

- Supported Python: 3.12-3.14 (tested on 3.12-3.14).
- Default dev Python: 3.12 (SSOT: `tool.di_effect.python.default`).
- Python 3.12 stdlib APIs are imported directly; do not add local compatibility wrappers.
- Use direct `attrs` imports for value objects and declare `attrs` in the importing package.
- Runtime primitives live under their semantic owners, for example
  `di_effect_core.runtime.maps.backend`.

---

## Development

### Environment and Dependencies

- Host env contract: [host_env.toml](.config/tooling/repo/host_env.toml) and [pixi.toml](pixi.toml)
  plus [pixi.lock](pixi.lock) (single host-env authority; ENV-01 materializes
  `.pixi/envs/di-effect`, performs lock-first dependency sync, and writes the shared readiness
  proof).
- `.pixi/` is a root-local ignored tool materialization, not part of the canonical `var/` output
  taxonomy.
- Do not run `uv` project-mode commands such as `uv run`, `uv sync`, `uv lock`, `uv add`,
  `uv remove`, or `uv venv` at repo root. Those commands create alternate `.venv/` and `uv.lock`
  residue beside the canonical pixi surfaces. If `uv` is needed at root, keep it to `uvx`,
  `uv tool`, and `uv pip ...`.
- Canonical host env bootstrap/apply: [ENV-01](docs/guides/reference/runbook-registry.md).
- Canonical interpreter discovery: [ENV-02](docs/guides/reference/runbook-registry.md).
- Dev deps bundle: [ENV-03](docs/guides/reference/runbook-registry.md) (lock-first) and
  [ENV-04](docs/guides/reference/runbook-registry.md) (floating fallback). SSOT:
  [`pyproject.toml`](pyproject.toml) `tool.di_effect.dev_requirements`.
- Optional deps (pydantic base):
  [`.config/requirements/requirements-optional-pydantic.txt`][config-optional-pydantic].
- Optional deps (pydantic profiles, install in separate envs):
  [orchestration requirements][config-optional-pydantic-orchestration],
  [governance requirements][config-optional-pydantic-governance],
  [database requirements][config-optional-pydantic-db], and
  [data engineering requirements][config-optional-pydantic-dataeng].
- Use [RUN-73](docs/guides/reference/runbook-registry.md) for optional lockfiles.
- Dev lockfile: [`.config/requirements/requirements-dev.lock`][config-dev-lockfile] (plus optional
  lockfiles via [RUN-72](docs/guides/reference/runbook-registry.md)).
- Build a package: [RUN-97](docs/guides/reference/runbook-registry.md).
- Install editable: [ENV-12](docs/guides/reference/runbook-registry.md).
- Optional: install `immutables` for the fastest map backend
  ([ENV-13](docs/guides/reference/runbook-registry.md); Windows may require Visual C++ Build Tools
  if no wheel exists).
- Integration env template:
  [`.config/env/integration/.env.integration.example`][config-integration-env-template] (copy to the
  local `.env.integration.local` override or export vars; keep the local file untracked).

### Quality and Commands

- justfile shortcuts: [RUN-70](docs/guides/reference/runbook-registry.md) (policy),
  [RUN-71](docs/guides/reference/runbook-registry.md) (test),
  [RUN-72](docs/guides/reference/runbook-registry.md) (lock),
  [RUN-73](docs/guides/reference/runbook-registry.md) (lock-optional),
  [RUN-75](docs/guides/reference/runbook-registry.md) to
  [RUN-79](docs/guides/reference/runbook-registry.md) (check/lint/format/type-check).
- Policy gates: [RUN-01](docs/guides/reference/runbook-registry.md).
- Policy gate details: [RUN-02](docs/guides/reference/runbook-registry.md) to
  [RUN-07](docs/guides/reference/runbook-registry.md), plus dependency and package-boundary checks
  [SSOT-15](docs/guides/reference/runbook-registry.md),
  [SSOT-16](docs/guides/reference/runbook-registry.md), and
  [SSOT-16A](docs/guides/reference/runbook-registry.md).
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
- Optional tox matrix projection: [RUN-98](docs/guides/reference/runbook-registry.md).

### Tooling and IDE

- Local full gate: [pipeline control][implementation-ci-pipeline-control]
  (`di-effect ci pipeline --mode full`; optional alias: `just ci`).
- CI templates: [`.config/ci/README.md`](.config/ci/README.md) (GitLab/GitHub + local CI template).
- Generate hosted CI files on demand with `di-effect ci templates sync --target github --force` or
  `di-effect ci templates sync --target gitlab --force`.
- Check hosted CI drift vs templates with
  `di-effect ci templates sync --target github,gitlab --check`.
- Optional tooling configs: [`.config/tooling/README.md`](.config/tooling/README.md) and
  [`.pre-commit-config.yaml`](.pre-commit-config.yaml).
- Command registry:
  [docs/guides/reference/runbook-registry.md](docs/guides/reference/runbook-registry.md)
  (ENV/RUN/SSOT IDs + canonical CLI).
- IDE sync (PyCharm): `just ide-sync` updates the PyCharm settings tree under
  [`.config/ide/`](.config/ide/README.md); apply locally with `di-effect workspace ide apply`
  ([`control.py`][implementation-ide-control-apply]) or `just ide-apply`; use
  `di-effect workspace ide sync --ide-dir .idea` ([`control.py`][implementation-ide-control-sync])
  only for low-level direct sync. Check with `just ide-check`.
- Regenerate requirements (from pyproject), tooling, policy appendices:
  [RUN-61](docs/guides/reference/runbook-registry.md) to
  [RUN-64](docs/guides/reference/runbook-registry.md).
- SSOT maintenance: update canonical docs via [docs/README.md](docs/README.md); use
  [SSOT-09](docs/guides/reference/runbook-registry.md) for count checks.

---

## Autonomous Workflow

- Run unattended maintenance with `di-effect repo autonomy single-agent`.
- Summarize and gate follow-up defaults with
  `di-effect repo governance report handoff-recovery --check`.
- Review `var/artifacts/autonomy/latest_cycle.json` and `var/artifacts/autonomy/events.jsonl` for
  cycle evidence and revisit items.

Example (daily):

```bash
di-effect repo autonomy single-agent --profile daily --stage full --invocation-trigger scheduled --invocation-reason auto_daily --enable-opportunity-discovery --verify-mode fast
di-effect repo governance report handoff-recovery --check
```

---

## Examples

- See [examples/README.md](examples/README.md) for a minimal pipeline-to-orchestration adapter flow.

See [docs/planning/archive/ecosystem/eco-001-ecosystem-plan.md][planning-ecosystem-archive] for the
ecosystem plan.

[adr-package-ontology]: docs/decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md
[config-dev-lockfile]: .config/requirements/requirements-dev.lock
[config-integration-env-template]: .config/env/integration/.env.integration.example
[config-optional-pydantic]: .config/requirements/requirements-optional-pydantic.txt
[config-optional-pydantic-dataeng]: .config/requirements/requirements-optional-pydantic-dataeng.txt
[config-optional-pydantic-db]: .config/requirements/requirements-optional-pydantic-db.txt
[config-optional-pydantic-governance]: .config/requirements/requirements-optional-pydantic-governance.txt
[config-optional-pydantic-orchestration]: .config/requirements/requirements-optional-pydantic-orchestration.txt
[implementation-ci-pipeline-control]: packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py
[implementation-ide-control-apply]: packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[implementation-ide-control-sync]: packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[planning-ecosystem-archive]: docs/planning/archive/ecosystem/eco-001-ecosystem-plan.md
[runbook-registry]: docs/guides/reference/runbook-registry.md
