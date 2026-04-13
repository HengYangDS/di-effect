# Repo Layout and Artifact Policy

- **Goal**: Keep source clean and predictable. All generated output belongs under `var/`.
- **Scope**: Applies to the whole repo, including tools, tests, and examples.
- **Status**: Active
- **Last Updated**: 2026-03-03
- **Reference map**: [Reference Guides Index](README.md)

## Top-Level Layout

This table highlights the primary top-level surfaces. The exact approved root-entry allowlist
enforced by
[`.config/tooling/repo/repo_root_layout.toml`](../../../.config/tooling/repo/repo_root_layout.toml);
local Git metadata and ignored host-only state stay outside that machine policy.

| Path                                                                                                | Purpose                     | Notes                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| --------------------------------------------------------------------------------------------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [`.config/`](../../../.config/README.md)                                                            | Tooling configs             | Curated config surface. Source templates under [`.config/ci/`](../../../.config/ci/README.md), [`.config/env/`](../../../.config/env/README.md), [`.config/lint/`](../../../.config/lint/README.md), [`.config/ide/`](../../../.config/ide/README.md); generated manifests under [`.config/requirements/`](../../../.config/requirements/README.md); tooling env manifests under [`.config/tooling/`](../../../.config/tooling/README.md). |
| [`.aiassistant/`](../../../.aiassistant/rules/README.md)                                            | IDE AI adapters             | JetBrains AI Assistant rule adapters; optional local consumer, not repository truth.                                                                                                                                                                                                                                                                                                                                                       |
| [`.aiignore`](../../../.aiignore)                                                                   | AI ignore config            | Excludes local AI assistant state such as [`.gitlab-ci-local/`](../../../.gitlab-ci-local/); not normative repo truth.                                                                                                                                                                                                                                                                                                                     |
| [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)                                       | Pre-commit hooks            | Must live at repo root for default discovery by pre-commit.                                                                                                                                                                                                                                                                                                                                                                                |
| [`.pre-commit-fast.yaml`](../../../.pre-commit-fast.yaml)                                           | Fast pre-commit             | Fast-lane subset used by the default local commit path in [`.githooks/pre-commit`](../../../.githooks/pre-commit).                                                                                                                                                                                                                                                                                                                         |
| [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml)                                     | GitHub workflows            | Optional generated workflow file; keep source templates under [`.config/ci/README.md`](../../../.config/ci/README.md).                                                                                                                                                                                                                                                                                                                     |
| [`.gitlab-ci.yml`](../../../.gitlab-ci.yml)                                                         | GitLab CI pipeline          | Optional generated pipeline file; template source is [`.config/ci/gitlab-ci.yml.template`](../../../.config/ci/gitlab-ci.yml.template).                                                                                                                                                                                                                                                                                                    |
| [`.gitlab/`](../../../.gitlab/)                                                                     | GitLab metadata             | Merge request templates and GitLab-specific review surfaces.                                                                                                                                                                                                                                                                                                                                                                               |
| [`.gitlab-ci-local/`](../../../.gitlab-ci-local/)                                                   | Local CI placeholder        | Reserved root for local GitLab CI helper state; keep only tracked sentinels and ignored local runtime files.                                                                                                                                                                                                                                                                                                                               |
| [`.githooks/`](../../../.githooks/)                                                                 | Git hooks                   | Enable with `git config core.hooksPath .githooks`.                                                                                                                                                                                                                                                                                                                                                                                         |
| [`AGENTS.md`](../../../AGENTS.md)                                                                   | Agent entrypoint            | Backend-neutral activation entrypoint for repo-aware agents.                                                                                                                                                                                                                                                                                                                                                                               |
| [`README.md`](../../../README.md)                                                                   | Repo overview               | Human-facing repo entrypoint and navigation surface.                                                                                                                                                                                                                                                                                                                                                                                       |
| [`justfile`](../../../justfile)                                                                     | Task runner                 | Canonical local command registry and workflow entrypoint.                                                                                                                                                                                                                                                                                                                                                                                  |
| [`pyproject.toml`](../../../pyproject.toml)                                                         | Python project config       | Monorepo packaging, build metadata, and Python tool configuration.                                                                                                                                                                                                                                                                                                                                                                         |
| [`repo_path_bootstrap.py`](../../../repo_path_bootstrap.py)                                         | Import path bootstrap       | Shared helper that prepends the repo root plus package `src/` paths for root startup hooks such as [`sitecustomize.py`](../../../sitecustomize.py) and test/bootstrap surfaces.                                                                                                                                                                                                                                                            |
| [`docs/`](../../README.md)                                                                          | Documentation               | SSOT lives in [docs/README.md](../../README.md); research notes live in [`docs/studies/`](../../studies/README.md) (non-normative).                                                                                                                                                                                                                                                                                                        |
| [`openspec/config.yaml`](../../../openspec/config.yaml)                                             | OpenSpec config             | Project-level OpenSpec configuration: default schema, context injection, per-artifact rules. See [customization docs](https://github.com/Fission-AI/OpenSpec/blob/main/docs/customization.md).                                                                                                                                                                                                                                             |
| [`openspec/specs/`](../../../openspec/specs/README.md)                                              | Specs                       | Capability-organized behavior specs (`<capability>/spec.md`), source of truth for live system behavior. See [openspec/specs/README.md](../../../openspec/specs/README.md).                                                                                                                                                                                                                                                                 |
| [`openspec/changes/`](../../../openspec/changes/README.md)                                          | Changes                     | Folder-per-change proposals with artifacts (`.openspec.yaml`, `proposal.md`, `tasks.md`, `design.md`, delta specs). See [openspec/changes/README.md](../../../openspec/changes/README.md).                                                                                                                                                                                                                                                 |
| [`docs/adr/`](../../adr/README.md)                                                                  | ADR                         | Architecture Decision Records. See [ADR Index](../../adr/adr-index.md).                                                                                                                                                                                                                                                                                                                                                                    |
| [`docs/dec/`](../../dec/README.md)                                                                  | DEC                         | Tooling and process decisions. See [DEC Index](../../dec/README.md). Separate from ADR.                                                                                                                                                                                                                                                                                                                                                    |
| [`examples/`](../../../examples/README.md)                                                          | Examples                    | Runtime artifacts go to `var/`. See [examples/README.md](../../../examples/README.md).                                                                                                                                                                                                                                                                                                                                                     |
| [`packages/`](../../../packages/)                                                                   | Monorepo packages           | src layout per package.                                                                                                                                                                                                                                                                                                                                                                                                                    |
| [`resources/`](../../../resources/README.md)                                                        | Resource registry           | Non-code resource packs, schemas, registries, and lockfiles consumed by pipelines and examples.                                                                                                                                                                                                                                                                                                                                            |
| [`rules/`](../../../rules/README.md)                                                                | Policy rules                | Guidelines, lint baselines, and Vale styles.                                                                                                                                                                                                                                                                                                                                                                                               |
| [`scripts/`](../../../scripts/README.md)                                                            | Automation                  | See RUN/ENV registry and [scripts/README.md](../../../scripts/README.md).                                                                                                                                                                                                                                                                                                                                                                  |
| [`skills/`](../../../skills/README.md)                                                              | Local AI skills             | Tracked, agent-agnostic workflow skills (`SKILL.md` bundles) for reusable repo execution, including shared OpenSpec action skills and di-effect-specific policy extensions. See [skills/README.md](../../../skills/README.md).                                                                                                                                                                                                             |
| [`system/`](../../../system/tao.md)                                                                 | Governance kernel bootstrap | Semantic governance bootstrap surface; future kernel center, not yet merge-time authority.                                                                                                                                                                                                                                                                                                                                                 |
| [`tests/`](../../../tests/)                                                                         | Test suites                 | Outputs go to `var/reports/tests/`.                                                                                                                                                                                                                                                                                                                                                                                                        |
| [`tools/`](../../../tools/README.md)                                                                | Tool configs                | Compose files, templates; no state.                                                                                                                                                                                                                                                                                                                                                                                                        |
| `var/`                                                                                              | Runtime artifacts           | Canonical location below.                                                                                                                                                                                                                                                                                                                                                                                                                  |
| [`.config/tooling/repo/repo_root_layout.toml`](../../../.config/tooling/repo/repo_root_layout.toml) | Root allowlist              | Exact approved repo-root file and directory set enforced by [check_repo_root_layout.py](../../../scripts/checks/check_repo_root_layout.py).                                                                                                                                                                                                                                                                                                |
| [`sitecustomize.py`](../../../sitecustomize.py)                                                     | Runtime hook                | Routes pycache/Hypothesis to `var/cache/`.                                                                                                                                                                                                                                                                                                                                                                                                 |

Other approved repo-root control files such as [`.editorconfig`](../../../.editorconfig),
[`.gitattributes`](../../../.gitattributes), [`.gitleaksignore`](../../../.gitleaksignore),
[`.node-version`](../../../.node-version), [`LICENSE`](../../../LICENSE), [`NOTICE`](../../../NOTICE),
[`conftest.py`](../../../conftest.py), [`repo_path_bootstrap.py`](../../../repo_path_bootstrap.py),
and [`tox.ini`](../../../tox.ini) are intentionally tracked via the machine allowlist even when
omitted from the summary table above.

______________________________________________________________________

## Naming and Casing Conventions (Repo-wide)

### Directories

- Prefer names that encode the stable domain object, not editorial posture, migration stage, or
  temporary status.
- Default: lowercase `snake_case` for internal implementation directories that already follow a
  local internal convention.
- User-facing domain roots and package roots use `kebab-case` (for example
  [`packages/di-effect-core/README.md`](../../../packages/di-effect-core/README.md),
  [`docs/guides/data-platform/README.md`](../data-platform/README.md)).
- Explicit lifecycle containers are allowed only when the directory itself is the governed concept
  (for example [`docs/adr/accepted/`](../../adr/accepted/), [`docs/adr/archive/`](../../adr/archive/), [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md)); do not
  invent new lifecycle folders without SSOT approval.
- [`openspec/changes/`](../../../openspec/changes/): folder names use semantic `kebab-case`
  slugs; [`openspec/specs/`](../../../openspec/specs/): `<capability>/spec.md` plus optional
  sibling `design.md`.

### Markdown Files

- Index files: always `README.md`.
- Default: lowercase `kebab-case.md`.
- Convention files keep their tracked canonical names only where the local surface requires them:
  `README.md`, `CHANGELOG.md`, `SKILL.md`, `CONTRIBUTING.md`, `LICENSE`. Repo-root
  [AGENTS.md](../../../AGENTS.md) is a stable entrypoint, not a general casing precedent.
- Registered series prefixes are allowed only in their canonical folders:
  `adr-`, `dec-`, `aar-`, `bp-`, `co-`, `eco-`, `ir-`.
- New series-prefix families require SSOT approval plus registration in
  [`.config/tooling/repo/semantic_naming.toml`](../../../.config/tooling/repo/semantic_naming.toml);
  do not invent ad hoc code families.
- Paths encode stable identity. Status, freshness, compatibility windows, and ownership belong in
  metadata, the registry, redirects, and stable-path contracts rather than in improvised filename
  wording.
- [`openspec/changes/`](../../../openspec/changes/): folder-per-change with `.openspec.yaml`,
  `proposal.md`, `tasks.md`, `design.md`.
- [`openspec/specs/`](../../../openspec/specs/): `<capability>/spec.md` using
  Requirements/Scenarios format; optional `design.md` documents capability boundaries.
- [`openspec/config.yaml`](../../../openspec/config.yaml): project-level configuration (schema,
  context, rules).
- Templates: [`openspec/changes/template.md`](../../../openspec/changes/template.md) and
  [`openspec/specs/template.md`](../../../openspec/specs/template.md).

### Naming Rules

- Name the object, not the editorial stance or temporary state. Avoid unstable tokens such as
  `current`, `latest`, `final`, `temp`, and rhetorical shells such as `full-picture` or
  `perfect-design` unless they are explicitly registered as historical debt.
- Prefer domain nouns over process shells. Words such as `plan`, `roadmap`, `summary`, and
  `report` are acceptable only when they are the actual artifact type.
- Keep one dominant concept per name; do not pack object, stage, audience, and migration intent
  into one slug.
- When a historical or consumer-facing path must remain for compatibility, register it in
  [`docs/_meta/redirects.toml`](../../_meta/redirects.toml) or [`.config/tooling/repo/semantic_naming.toml`](../../../.config/tooling/repo/semantic_naming.toml) instead of
  normalizing the debt into a new default.
- Registered semantic naming exceptions are path-bound debt records, not precedent. Remove them
  when the path disappears or when the current name no longer triggers the registered shell.
- Validate naming through [`check_doc_naming.py`](../../../scripts/checks/check_doc_naming.py),
  [`check_doc_filename_casing.py`](../../../scripts/checks/check_doc_filename_casing.py), and
  [`check_non_semantic_naming.py`](../../../scripts/checks/check_non_semantic_naming.py).

______________________________________________________________________

## Config Governance

- [`.config/`](../../../.config/) is a curated surface: only approved directories + README.
- Source templates live under [`.config/ci/`](../../../.config/ci/README.md), [`.config/env/`](../../../.config/env/README.md), [`.config/ide/`](../../../.config/ide/README.md), [`.config/lint/`](../../../.config/lint/README.md), and [`.config/tooling/`](../../../.config/tooling/README.md).
- Generated manifests live under [`.config/requirements/`](../../../.config/requirements/README.md)
  and are refreshed by
  [`generate_dev_requirements.py`](../../../scripts/generate/generate_dev_requirements.py),
  [`generate_optional_requirement_groups.py`](../../../scripts/generate/generate_optional_requirement_groups.py),
  and the [justfile lockfile shortcuts](runbook-registry-justfile-and-ci.md).
- Runtime artifacts belong under `var/`, never under [`.config/`](../../../.config/).

______________________________________________________________________

## `var/` Canonical Layout

| Path              | Purpose                                           |
| ----------------- | ------------------------------------------------- |
| `var/artifacts/`  | Generated assets (docs, e2e artifacts).           |
| `var/benchmarks/` | Benchmark data and baselines.                     |
| `var/cache/`      | Caches (pytest, ruff, mypy, hypothesis, pycache). |
| `var/data/`       | Local data files (DuckDB, snapshots).             |
| `var/evidence/`   | Evidence logs and run outputs.                    |
| `var/reports/`    | Test and coverage reports.                        |
| `var/tools/`      | Runtime state for external tools.                 |
| `var/tmp/`        | Scratch space and non-canonical moves.            |
| `var/venvs/`      | Tool-local or temporary virtualenvs only.         |

**Test outputs** live under `var/reports/tests/`:

- JUnit: `var/reports/tests/junit.xml`
- Coverage: `var/reports/tests/coverage.xml`
- Allure: `var/reports/tests/allure-results/` and `var/reports/tests/allure-report/`

______________________________________________________________________

## Artifact Taxonomy (SSOT)

Use MECE buckets; keep each output in exactly one place:

- **Evidence**: `var/evidence/` (auditable runs, logs, snapshots).
- **Artifacts**: `var/artifacts/` (generated assets and deliverables; docs builds under
  `var/artifacts/docs/`).
- **Benchmarks**: `var/benchmarks/` (pytest-benchmark outputs and baselines).
- **Reports**: `var/reports/` (test, coverage, quality reports).
- **Caches**: `var/cache/` (disposable caches only).
- **Data**: `var/data/` (local DBs and snapshots).
- **Tool state**: `var/tools/` (external service state).
- **Tmp**: `var/tmp/` (scratch space and non-canonical migrations).
- **Venvs**: `var/venvs/` is not the canonical primary dev baseline; use the tracked host env for
  shared development and reserve repo-local venvs for tool-local or temporary cases only.

The `var/` top level must contain only canonical directories.
[`check_var_layout.py`](../../../scripts/checks/check_var_layout.py) enforces this; use
[`normalize_var_layout.py`](../../../scripts/maintenance/normalize_var_layout.py) to normalize and
move strays into the canonical tree.

Artifacts are generated outputs (for example Sphinx HTML, diagrams, exports) and are not committed;
regenerate with [RUN-16](runbook-registry.md) or `just docs`.

______________________________________________________________________

## Tools Layout (Config vs State)

- [`tools/`](../../../tools/) stores config and compose definitions only.
- See [tools/README.md](../../../tools/README.md) for the config-to-state mapping.
- Tool state belongs in `var/tools/<tool>/` (DBs, indexes, logs, metadata).
- Integration stack state (Postgres/MySQL/Redis/RabbitMQ/Redpanda/MSSQL/DolphinDB) lives under
  `var/tools/integration/`.
- Allure CLI can live in `var/tools/allure/` (preferred); set `ALLURE_BIN` to a full path or PATH command name to override.
- dbt outputs are routed via `DI_EFFECT_DBT_VAR` (default: `var/tools/dbt`).
- Use [`normalize_tools_state.py`](../../../scripts/maintenance/normalize_tools_state.py) to
  normalize tool state when it lands under [`tools/`](../../../tools/).

______________________________________________________________________

## Artifact Rules

- All generated output must go under `var/`.
- Dependency manifests and lockfiles (`.config/requirements/requirements-*.txt`,
  `.config/requirements/requirements-*.lock`) are versioned inputs, not runtime artifacts.
- Runtime env templates live in [`.config/env/`](../../../.config/env/README.md); tooling env
  manifests (conda/venv) live in [`.config/tooling/`](../../../.config/tooling/README.md).
- Lint configs live under [`.config/lint/`](../../../.config/lint/README.md) with tool-specific
  files inside [`.config/lint/python/`](../../../.config/lint/python/README.md),
  [`.config/lint/markdown/`](../../../.config/lint/markdown/README.md), and
  [`.config/lint/prose/`](../../../.config/lint/prose/README.md); baselines and Vale styles live under
  [`rules/lint/`](../../../rules/lint/README.md).
- Do not write cache or report artifacts at repo root (e.g., `__pycache__`, `.pytest_cache`,
  `.hypothesis`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.venv`, `venv`, `.coverage*`,
  `coverage.xml`, `coverage.json`, `junit.xml`, `htmlcov`, `test-reports`, `allure-*`).
- Tool state must not live under [`tools/`](../../../tools/)
  (guarded by [`check_tools_state.py`](../../../scripts/checks/check_tools_state.py)).
- Tool caches (for example, `tools/**/__pycache__`) must be removed; use
  [`clean_artifacts.py`](../../../scripts/maintenance/clean_artifacts.py).
- Rely on [`sitecustomize.py`](../../../sitecustomize.py) to route pycache/Hypothesis storage into
  `var/cache/`.
- Propagate `PYTHONPYCACHEPREFIX=var/cache/pycache` to tool containers so caches stay out of
  [`tools/README.md`](../../../tools/README.md).

______________________________________________________________________

## Maintenance

- Normalize layout: [`normalize_var_layout.py`](../../../scripts/maintenance/normalize_var_layout.py).
- Clean root artifacts: [`clean_artifacts.py`](../../../scripts/maintenance/clean_artifacts.py).

______________________________________________________________________

## Retention and Quarantine Exceptions

- [`normalize_var_layout.py`](../../../scripts/maintenance/normalize_var_layout.py) moves known
  non-canonical roots (for example airflow, e2e artifacts, test reports) into canonical subtrees
  (such as `var/tools/integration/`, `var/artifacts/e2e/`, and `var/reports/tests/`) instead of
  deleting them.
- Unknown `var/` entries are quarantined under `var/tmp/noncanonical/` for manual review.
- [`clean_artifacts.py`](../../../scripts/maintenance/clean_artifacts.py) leaves `var/` untouched
  unless `--include-var` is set; use that flag only when intentional cleanup is required.
