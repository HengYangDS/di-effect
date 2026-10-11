# Repo Layout and Artifact Policy

- **Status**: Active
- **Last Updated**: 2026-10-11
- **Reference map**: [Reference Guides Index](README.md)

## Top-Level Layout

This table highlights the primary top-level surfaces. The exact approved root-entry allowlist
enforced by [`.config/tooling/repo/repo_root_layout.toml`][policy-repo-root-layout]; local Git
metadata and ignored host-only state stay outside that machine policy.

| Path                                                                                                | Purpose                     | Notes                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| --------------------------------------------------------------------------------------------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [`.config/`](../../../.config/README.md)                                                            | Tooling configs             | Curated config surface. Source templates under [`.config/ci/`](../../../.config/ci/README.md), [`.config/env/`](../../../.config/env/README.md), [`.config/lint/`](../../../.config/lint/README.md), [`.config/ide/`](../../../.config/ide/README.md); generated manifests under [`.config/requirements/`](../../../.config/requirements/README.md); tooling env manifests under [`.config/tooling/`](../../../.config/tooling/README.md). |
| [`.aiassistant/`](../../../.aiassistant/rules/README.md)                                            | IDE AI adapters             | JetBrains AI Assistant rule adapters; optional local consumer, not repository truth.                                                                                                                                                                                                                                                                                                                                                       |
| [`.aiignore`](../../../.aiignore)                                                                   | AI ignore config            | Excludes local AI assistant state such as [`.gitlab-ci-local/`](../../../.gitlab-ci-local); not normative repo truth.                                                                                                                                                                                                                                                                                                                      |
| [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)                                       | Pre-commit hooks            | Must live at repo root for default discovery by pre-commit.                                                                                                                                                                                                                                                                                                                                                                                |
| [`.pre-commit-fast.yaml`](../../../.pre-commit-fast.yaml)                                           | Fast pre-commit             | Fast-lane subset used by the default local commit path in [`.githooks/pre-commit`](../../../.githooks/pre-commit).                                                                                                                                                                                                                                                                                                                         |
| [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml)                                     | GitHub workflows            | Tracked generated workflow projection; keep source templates under [`.config/ci/README.md`](../../../.config/ci/README.md) and refresh via [`packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py).                                                                                                                              |
| [`.gitlab-ci.yml`](../../../.gitlab-ci.yml)                                                         | GitLab CI pipeline          | Tracked generated pipeline projection; template source is [`.config/ci/templates/hosted/gitlab-ci.yml`](../../../.config/ci/templates/hosted/gitlab-ci.yml) and refresh is handled by [`packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py).                                                                                   |
| [`.gitlab/`](../../../.gitlab)                                                                      | GitLab metadata             | Merge request templates and GitLab-specific review surfaces.                                                                                                                                                                                                                                                                                                                                                                               |
| [`.gitlab-ci-local/`](../../../.gitlab-ci-local)                                                    | Local CI placeholder        | Reserved root for local GitLab CI helper state; keep only tracked sentinels and ignored local runtime files.                                                                                                                                                                                                                                                                                                                               |
| [`.githooks/`](../../../.githooks)                                                                  | Git hooks                   | Bootstrap with `di-effect repo workspace setup-git`.                                                                                                                                                                                                                                                                                                                                                                                       |
| [`AGENTS.md`](../../../AGENTS.md)                                                                   | Agent entrypoint            | Backend-neutral activation entrypoint for repo-aware agents.                                                                                                                                                                                                                                                                                                                                                                               |
| [`di-effect`](../../../di-effect)                                                                   | Root command launcher       | Canonical checkout-local launcher for the public `di-effect ...` command plane; delegates to [`repo_path_bootstrap.py`](../../../repo_path_bootstrap.py).                                                                                                                                                                                                                                                                                  |
| [`README.md`](../../../README.md)                                                                   | Repo overview               | Human-facing repo entrypoint and navigation surface.                                                                                                                                                                                                                                                                                                                                                                                       |
| [`LICENSE`](../../../LICENSE)                                                                       | License                     | Root legal surface recognized by repository hosting providers.                                                                                                                                                                                                                                                                                                                                                                             |
| [`CHANGELOG.md`](../../../CHANGELOG.md)                                                             | Release history             | Project-level release history recognized by repository hosting providers; packages and docs release hub link here instead of keeping another changelog.                                                                                                                                                                                                                                                                                    |
| [`CONTRIBUTING.md`](../../../CONTRIBUTING.md)                                                       | Contribution guide          | Project-level contribution guide recognized by repository hosting providers; docs link here rather than keeping a second onboarding contribution guide.                                                                                                                                                                                                                                                                                    |
| [`justfile`](../../../justfile)                                                                     | Task runner                 | Canonical local command registry and workflow entrypoint.                                                                                                                                                                                                                                                                                                                                                                                  |
| [`pixi.toml`](../../../pixi.toml)                                                                   | Host-env manifest           | Canonical pixi workspace manifest for the tracked developer environment substrate.                                                                                                                                                                                                                                                                                                                                                         |
| [`pixi.lock`](../../../pixi.lock)                                                                   | Host-env lockfile           | Tracked pixi lockfile; keeps the worktree-local host env reproducible.                                                                                                                                                                                                                                                                                                                                                                     |
| [`pyproject.toml`](../../../pyproject.toml)                                                         | Python project config       | Monorepo packaging, build metadata, and Python tool configuration.                                                                                                                                                                                                                                                                                                                                                                         |
| [`repo_path_bootstrap.py`](../../../repo_path_bootstrap.py)                                         | Import path bootstrap       | Shared helper that prepends the repo root plus package `src/` paths for root startup hooks such as [`sitecustomize.py`](../../../sitecustomize.py) and test/bootstrap surfaces.                                                                                                                                                                                                                                                            |
| [`docs/`](../../README.md)                                                                          | Documentation               | SSOT lives in [docs/README.md](../../README.md); research notes live in [`docs/studies/`](../../studies/README.md) (non-normative).                                                                                                                                                                                                                                                                                                        |
| [`openspec/`](../../../openspec/README.md)                                                          | OpenSpec system             | Repo-local change and live capability contract surface. See [openspec/README.md](../../../openspec/README.md).                                                                                                                                                                                                                                                                                                                             |
| [`openspec/specs/`](../../../openspec/specs/README.md)                                              | Specs                       | Capability-organized behavior specs (`<capability>/spec.md`), source of truth for live system behavior. See [openspec/specs/README.md](../../../openspec/specs/README.md).                                                                                                                                                                                                                                                                 |
| [`openspec/changes/`](../../../openspec/changes/README.md)                                          | Changes                     | Folder-per-change proposals with artifacts (`.openspec.yaml`, `proposal.md`, `tasks.md`, `design.md`, delta specs). See [openspec/changes/README.md](../../../openspec/changes/README.md).                                                                                                                                                                                                                                                 |
| [`docs/decisions/adr/`](../../decisions/adr/README.md)                                              | ADR                         | Architecture Decision Records. See [ADR Index](../../decisions/adr/adr-index.md).                                                                                                                                                                                                                                                                                                                                                          |
| [`docs/decisions/dec/`](../../decisions/dec/README.md)                                              | DEC                         | Tooling and process decisions. See [DEC Index](../../decisions/dec/dec-index.md). Separate from ADR.                                                                                                                                                                                                                                                                                                                                       |
| [`examples/`](../../../examples/README.md)                                                          | Examples                    | Runtime artifacts go to `var/`. Keep example families under semantic subdirectories once peer modules begin to sprawl. See [examples/README.md](../../../examples/README.md).                                                                                                                                                                                                                                                              |
| [`packages/`](../../../packages/README.md)                                                          | Monorepo packages           | Importable product code lives here. Prefer thin package roots plus semantic subpackages over wide flat module surfaces. Keep package-root docs/metadata thin and centralize release history in [`CHANGELOG.md`](../../../CHANGELOG.md).                                                                                                                                                                                                    |
| [`resources/`](../../../resources/README.md)                                                        | Resource registry           | Non-code resource packs, schemas, registries, and lockfiles consumed by pipelines and examples.                                                                                                                                                                                                                                                                                                                                            |
| [`rules/`](../../../rules/README.md)                                                                | Policy rules                | Guidelines, lint schemas, custom prose rules, and Vale styles.                                                                                                                                                                                                                                                                                                                                                                             |
| [`skills/`](../../../skills/README.md)                                                              | Local AI skills             | Tracked, agent-agnostic workflow skills (`SKILL.md` bundles) for reusable repo execution, including shared OpenSpec action skills and di-effect-specific policy extensions. See [skills/README.md](../../../skills/README.md).                                                                                                                                                                                                             |
| [`system/`](../../../system/README.md)                                                              | Governance kernel bootstrap | Governance kernel source surfaces (`tao`, routing, schemas). Runtime facts derived from the kernel live under `var/system/`.                                                                                                                                                                                                                                                                                                               |
| [`tests/`](../../../tests/README.md)                                                                | Test suites                 | Executable proof and tracked fixtures. Outputs go to `var/reports/tests/` and `var/benchmarks/`.                                                                                                                                                                                                                                                                                                                                           |
| [`tools/`](../../../tools/README.md)                                                                | Tool configs                | Compose files, templates; no state.                                                                                                                                                                                                                                                                                                                                                                                                        |
| `var/`                                                                                              | Runtime artifacts           | Canonical generated-output root. See [Var Canonical Layout](#var-canonical-layout) below.                                                                                                                                                                                                                                                                                                                                                  |
| [`.config/tooling/repo/repo_root_layout.toml`](../../../.config/tooling/repo/repo_root_layout.toml) | Root allowlist              | Exact approved repo-root file and directory set enforced by `di-effect repo check layout repo-root`.                                                                                                                                                                                                                                                                                                                                       |
| [`sitecustomize.py`](../../../sitecustomize.py)                                                     | Runtime hook                | Routes pycache/Hypothesis to `var/cache/`.                                                                                                                                                                                                                                                                                                                                                                                                 |

Other approved repo-root control files such as [`.editorconfig`](../../../.editorconfig),
[`.gitattributes`](../../../.gitattributes), [`.gitleaksignore`](../../../.gitleaksignore),
[`NOTICE`](../../../NOTICE), [`conftest.py`](../../../conftest.py),
[`di-effect`](../../../di-effect), [`repo_path_bootstrap.py`](../../../repo_path_bootstrap.py), and
[`tox.ini`](../../../tox.ini) are intentionally tracked via the machine allowlist even when omitted
from the summary table above.

---

## Root Admission Rules

- Repo root is a discovery surface, not an overflow zone.
- Add a new top-level directory only when it owns a distinct repo-wide subject and already has a
  `README.md` entrypoint. The one deliberate exception is `var/`, which stays runtime-only and is
  documented here instead of carrying tracked files.
- Keep root-required tool files thin. Put editable templates under
  [`.config/`](../../../.config/README.md) and generated state under `var/`.
- All generated output, reports, caches, local data, and tool state belong under `var/`, never as
  new peer roots beside it.
- `.serena/project.yml` is a tracked fixed-path Serena project entrypoint in the existing
  `host_and_tool_entrypoints` group. Its native `.serena/.gitignore` keeps caches and local
  overrides untracked; this entrypoint does not admit another generated-output root or permit
  protected-root mutation during native configuration migration.
- `.ethos/` is the tracked native ETHOS binding, not generated output or domain truth. Its profile
  binds stable repository identity and original domain gates; its workspace preserves current
  branch roles and signing. Mutable ETHOS identity state belongs under the Git common directory,
  not this checkout or a second task ledger. Generic incumbent removal requires same-subject
  comparative acceptance and verified recovery before retiring active bindings or unique evidence.
- `pixi.lock` is the canonical root host-env lockfile. A root `.venv/` or `uv.lock` is non-canonical
  residue produced when `uv` project-mode commands target the repo root and should be cleaned, not
  admitted into the root allowlist.
- Prefer the nearest existing owner surface before introducing a new root path. Group by domain
  subject, not by temporary project phase, migration step, or personal workflow.

---

## Root Semantic Groups

The machine-readable grouping lives in
[`.config/tooling/repo/repo_root_layout.toml`][policy-repo-root-layout] and is enforced by
`di-effect repo check layout repo-root`.

| Group                         | What belongs here                                                                                   | Admission rule                                                                                                                                                   |
| ----------------------------- | --------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `host_and_tool_entrypoints`   | Root-discovered files and directories for Git, CI, formatters, task runners, and env manifests.     | Keep only fixed-path tool entrypoints here. Move editable templates to [`.config/`](../../../.config/README.md) and runtime state to `var/`.                     |
| `repo_identity_and_bootstrap` | Human landing surfaces plus minimal interpreter/bootstrap hooks.                                    | Keep only thin root-facing entrypoints here. When logic grows, move implementation under the nearest semantic surface and keep a small wrapper only if required. |
| `governed_source_surfaces`    | Long-lived tracked source trees such as `docs/`, `packages/`, `openspec/`, `tests/`, and `system/`. | New root directories need a distinct owner subject plus their own `README.md` entrypoint.                                                                        |
| `runtime_and_proof_surfaces`  | `var/` and nothing else.                                                                            | Generated output gets one root. Do not add peer artifact or tool-state directories beside `var/`.                                                                |

---

## Ignored Local Root Exceptions

- `.pixi/` is allowed at repo root only as a local, ignored Pixi materialization coupled to the root
  [`pixi.toml`](../../../pixi.toml) and [`pixi.lock`](../../../pixi.lock).
- This is a tool-owned implementation surface, not repository truth and not part of the `var/`
  taxonomy.
- Repo-root `uv` usage is narrower: tool/requirements flows such as `uvx`, `uv tool`,
  `uv pip compile`, `uv pip sync`, and `uv pip install` are acceptable, but `uv` project-mode
  commands such as `uv run`, `uv sync`, `uv lock`, `uv add`, `uv remove`, and `uv venv` are not.
- Host-only client state such as IDE/editor roots like `.idea/` and `.vscode/`, plus similar
  tool-owned local directories, is a separate category: local consumer state rooted by the host
  tool, never canonical repo truth.
- For IDE/editor state, track shareable defaults under
  [`.config/ide/`](../../../.config/ide/README.md) and treat the local root directory as a
  disposable projection. In this repo, `.idea/` is a local PyCharm projection applied from
  [`.config/ide/pycharm/`](../../../.config/ide/pycharm).
- If PyCharm or another host tool materializes a repo-root `.venv/` or `uv.lock`, treat that as
  host-local residue from either a conflicting user-level SDK binding or a root-scoped `uv`
  project-mode command. Repair the binding with [`workspace/ide/sdk.py`][implementation-control] and
  keep repo-root interpreter/bootstrap flows on the canonical pixi path before cleaning the root
  artifacts.
- Do not generalize from either `.pixi/` or host-only client roots to other runtime state. New
  project-owned outputs still belong under `var/`.

---

## Canonical Successors

### Directories

- Prefer names that encode the stable domain object, not editorial posture, migration stage, or
  temporary status.
- Default: lowercase `snake_case` for internal implementation directories that already follow a
  local internal convention.
- User-facing domain roots and package roots use `kebab-case` (for example
  [`packages/di-effect-core/README.md`](../../../packages/di-effect-core/README.md),
  [`docs/guides/data-platform/README.md`](../data-platform/README.md)).
- Explicit lifecycle containers are allowed only when the directory itself is the governed concept
  (for example [`docs/decisions/adr/accepted/`](../../decisions/adr/accepted),
  [`docs/decisions/adr/archive/`](../../decisions/adr/archive),
  [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md)); do not invent new
  lifecycle folders without SSOT approval.
- [`openspec/changes/`](../../../openspec/changes): folder names use semantic `kebab-case` slugs;
  [`openspec/specs/`](../../../openspec/specs): `<capability>/spec.md` plus optional sibling
  `design.md`.

### Markdown Files

- Index files: always `README.md`.
- Default: lowercase `kebab-case.md`.
- Convention files keep their tracked canonical names only where the local surface requires them:
  `README.md`, `CHANGELOG.md`, `SKILL.md`, `CONTRIBUTING.md`, `LICENSE`. Use `CHANGELOG.md` for the
  repo-root release-history surface, not for `docs/` or package roots. Repo-root
  [AGENTS.md](../../../AGENTS.md) is a stable entrypoint, not a general casing precedent.
- Registered series prefixes are allowed only in their canonical folders: `adr-`, `dec-`, `aar-`,
  `bp-`, `co-`, `eco-`, `ir-`.
- New series-prefix families require SSOT approval plus registration in
  [`.config/tooling/repo/semantic_naming.toml`][policy-semantic-naming]; do not invent ad hoc code
  families.
- Paths encode stable identity. Status, freshness, compatibility windows, and ownership belong in
  metadata, the registry, redirects, and stable-path contracts rather than in improvised filename
  wording.
- [`openspec/changes/`](../../../openspec/changes): folder-per-change with `.openspec.yaml`,
  `proposal.md`, `tasks.md`, `design.md`.
- [`openspec/specs/`](../../../openspec/specs): `<capability>/spec.md` using Requirements/Scenarios
  format; optional `design.md` documents capability boundaries.
- [`openspec/config.yaml`](../../../openspec/config.yaml): project-level configuration (schema,
  context, rules).
- Templates: [`openspec/changes/template.md`](../../../openspec/changes/template.md) and
  [`openspec/specs/template.md`](../../../openspec/specs/template.md).

### Naming Rules

- Name the object, not the editorial stance or temporary state. Avoid unstable tokens such as
  `current`, `latest`, `final`, `temp`, and rhetorical shells such as `full-picture` or
  `perfect-design` unless they are explicitly registered as historical debt.
- Prefer domain nouns over process shells. Words such as `plan`, `roadmap`, `summary`, and `report`
  are acceptable only when they are the actual artifact type.
- Keep one dominant concept per name; do not pack object, stage, audience, and migration intent into
  one slug.
- When a historical or consumer-facing path must remain for compatibility, register it in
  [`docs/_meta/redirects.toml`](../../_meta/redirects.toml) or
  [`.config/tooling/repo/semantic_naming.toml`][policy-semantic-naming] instead of normalizing the
  debt into a new default.
- Registered semantic naming exceptions are path-bound debt records, not precedent. Remove them when
  the path disappears or when the current name no longer triggers the registered shell.
- Validate naming through [`governance.py`][implementation-governance] subcommands `naming` and
  `filename-casing`, and [`semantic.py`][implementation-semantic].

---

## Notes

- [`.config/`](../../../.config) is a curated surface: only approved directories + README.
- Source templates live under [`.config/ci/`](../../../.config/ci/README.md),
  [`.config/env/`](../../../.config/env/README.md),
  [`.config/ide/`](../../../.config/ide/README.md),
  [`.config/lint/`](../../../.config/lint/README.md), and
  [`.config/tooling/`](../../../.config/tooling/README.md).
- Generated manifests live under [`.config/requirements/`](../../../.config/requirements/README.md)
  and are refreshed by [`generate_dev_requirements.py`][implementation-dev],
  [`generate_optional_requirement_groups.py`][implementation-optional-groups], and the
  [justfile lockfile shortcuts](runbook-registry-justfile-and-ci.md).
- Runtime artifacts belong under `var/`, never under [`.config/`](../../../.config).

---

## `var/` Canonical Layout

| Path              | Purpose                                           |
| ----------------- | ------------------------------------------------- |
| `var/artifacts/`  | Generated assets (docs, e2e artifacts).           |
| `var/benchmarks/` | Benchmark data and baselines.                     |
| `var/cache/`      | Caches (pytest, ruff, mypy, hypothesis, pycache). |
| `var/data/`       | Local data files (DuckDB, snapshots).             |
| `var/evidence/`   | Evidence logs and run outputs.                    |
| `var/system/`     | Chronicle and other kernel-derived system facts.  |
| `var/reports/`    | Test and coverage reports.                        |
| `var/tools/`      | Runtime state for external tools.                 |
| `var/tmp/`        | Scratch space and non-canonical moves.            |
| `var/venvs/`      | Tool-local or temporary virtualenvs only.         |

Design rule:

- First principle: `var/` organizes repo-owned runtime products by lifecycle class first, not by
  team, campaign, or temporary initiative.
- Preferred top-level classes are `artifacts`, `benchmarks`, `cache`, `data`, `evidence`, `reports`,
  `tmp`, and `venvs`.
- `var/system/` and `var/tools/` are deliberate top-level exceptions. They stay top-level because
  they are live runtime subject projections with fixed-path semantics; forcing them under an
  artifact class would hide what they are and destabilize consumers.
- Keep `var/` top-level additions rare. If a new name is not an artifact class or one of the two
  registered runtime-subject projections, the problem is usually misclassification.
- Prefer semantic ownership at the second level, for example `var/reports/tests/`,
  `var/artifacts/docs/`, or `var/tools/<tool>/`.
- Under `var/artifacts/`, the second level is mandatory semantic grouping. Register new buckets in
  [`.config/tooling/repo/artifacts.toml`](../../../.config/tooling/repo/artifacts.toml); direct
  files at `var/artifacts/` root are non-canonical residue.
- Under `var/reports/`, the root is a registry of semantic report buckets such as `tests/`,
  `quality/`, or `compliance/`; direct root files are non-canonical unless explicitly registered in
  policy.
- Registered singleton report files inside a bucket keep one fixed canonical name, for example
  `var/reports/system/cli_plugins.json`; suffixed siblings such as `cli_plugins_1.json` are residue,
  not new semantic objects.
- Under `var/evidence/`, the root is reserved for stable aggregate indexes. Run-specific proof
  belongs in tagged subdirectories; the documented baseline `latest.json` is the canonical root
  singleton.
- Under `var/tools/`, the second level is a registered runtime subject. Keep active control-plane
  state under `var/tools/control_plane/`, MCP state under `var/tools/mcp/`, and register new
  tool-state subjects in
  [`.config/tooling/repo/artifacts.toml`](../../../.config/tooling/repo/artifacts.toml) before
  writing there. Retired projections such as `var/tools/agents/` are residue.
- Under `var/artifacts/completions/`, the canonical host-stable default is the Bash completion
  projection. Other shells are opt-in with `di-effect repo workspace completions --shell <shell>`;
  full completion generation prunes stale shell and command-slug files from the output tree.

**Test outputs** live under `var/reports/tests/`:

- JUnit: `var/reports/tests/junit.xml`
- Coverage: `var/reports/tests/coverage.xml`
- Allure: `var/reports/tests/allure-results/` and `var/reports/tests/allure-report/`

---

## Artifact Taxonomy (SSOT)

Use MECE buckets; keep each output in exactly one place:

- **Evidence**: `var/evidence/` (auditable runs, logs, snapshots).
- **Artifacts**: `var/artifacts/` (generated assets and deliverables; docs builds under
  `var/artifacts/docs/`).
- **Benchmarks**: `var/benchmarks/` (pytest-benchmark outputs and baselines).
- **Reports**: `var/reports/` (test, coverage, quality reports).
- **Caches**: `var/cache/` (disposable caches only).
- **Data**: `var/data/` (local DBs and snapshots).
- **System facts**: `var/system/` (registered runtime-subject projection for chronicle streams and
  other kernel-derived facts).
- **Tool state**: `var/tools/` (registered runtime-subject projection for external service state).
- **Tmp**: `var/tmp/` (scratch space and non-canonical migrations).
- **Venvs**: `var/venvs/` is not the canonical primary dev baseline; use the tracked pixi host env
  for development and reserve repo-local venvs for tool-local or temporary cases only.
- Retired singular `var/venv/` is non-canonical residue; normalize it into `var/venvs/` rather than
  creating new singular alias paths.

Convergence note:

- The current `var/` top level is canonical, but not a license to mix arbitrary subject names with
  artifact classes. When extending the tree, first ask whether the new path is really a cache,
  report, artifact, data store, evidence bundle, temp surface, or tool state.
- If not, the problem is usually misclassification, not a missing top-level directory.

The `var/` top level must contain only canonical directories, `var/artifacts/` and `var/reports/`
must contain only registered second-level buckets, and `var/evidence/` root must contain only
registered singleton index files. `di-effect repo check layout var` enforces these layers; use
[`di-effect repo normalize layout-state-var`][implementation-var-state] to normalize and move strays
into the canonical tree.

Artifacts are generated outputs (for example Sphinx HTML, diagrams, exports) and are not committed;
regenerate with [RUN-16](runbook-registry.md) or `just docs`.

---

## Tools Layout (Config vs State)

- [`tools/`](../../../tools) stores config and compose definitions only.
- See [tools/README.md](../../../tools/README.md) for the config-to-state mapping.
- Tool state belongs in `var/tools/<tool>/` (DBs, indexes, logs, metadata).
- Integration stack state (Postgres/MySQL/Redis/RabbitMQ/Redpanda/MSSQL/DolphinDB) lives under
  `var/tools/integration/`.
- Allure CLI can live in `var/tools/allure/` (preferred); set `ALLURE_BIN` to a full path or PATH
  command name to override.
- dbt outputs are routed via `DI_EFFECT_DBT_VAR` (default: `var/tools/dbt`).
- Use [`di-effect repo normalize layout-state-tools`][implementation-var-state] to normalize tool
  state when it lands under [`tools/`](../../../tools).

---

## Artifact Rules

- All generated output must go under `var/`.
- Dependency manifests and lockfiles (`.config/requirements/requirements-*.txt`,
  `.config/requirements/requirements-*.lock`) are versioned inputs, not runtime artifacts.
- Runtime env templates live in [`.config/env/`](../../../.config/env/README.md); tooling env
  manifests and contracts live in [`.config/tooling/`](../../../.config/tooling/README.md), with the
  canonical host-env manifest tracked at [`pixi.toml`](../../../pixi.toml).
- Lint configs live under [`.config/lint/`](../../../.config/lint/README.md) with tool-specific
  files inside [`.config/lint/python/`](../../../.config/lint/python/README.md),
  [`.config/lint/markdown/`](../../../.config/lint/markdown/README.md), and
  [`.config/lint/prose/`](../../../.config/lint/prose/README.md); lint schemas and Vale styles live
  under [`rules/lint/`](../../../rules/lint/README.md).
- Do not write cache or report artifacts at repo root (e.g., `__pycache__`, `.pytest_cache`,
  `.hypothesis`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.venv`, `venv`, `.coverage*`,
  `coverage.xml`, `coverage.json`, `junit.xml`, `htmlcov`, `test-reports`, `allure-*`).
- Tool state must not live under [`tools/`](../../../tools) (guarded by
  [`check_tools_state.py`][implementation-tools-state]).
- Tool caches (for example, `tools/**/__pycache__`) must be removed; use
  [`di-effect repo cleanup artifacts`][implementation-cleanup].
- Rely on [`sitecustomize.py`](../../../sitecustomize.py) to route pycache/Hypothesis storage into
  `var/cache/`.
- Propagate `PYTHONPYCACHEPREFIX=var/cache/pycache` to tool containers so caches stay out of
  [`tools/README.md`](../../../tools/README.md).

---

## Maintenance

- Normalize layout: [`di-effect repo normalize layout-state-var`][implementation-var-state].
- Clean root artifacts: [`di-effect repo cleanup artifacts`][implementation-cleanup].
- Enforce no-residue closeout:
  [`di-effect repo check artifacts backup-residue`][implementation-backup-residue].

---

## Retention and Quarantine Exceptions

- [`di-effect repo normalize layout-state-var`][implementation-var-state] moves known non-canonical
  roots (for example airflow, e2e artifacts, test reports) into canonical subtrees (such as
  `var/tools/integration/`, `var/artifacts/e2e/`, and `var/reports/tests/`) instead of deleting
  them.
- Unknown `var/` entries are quarantined under `var/tmp/noncanonical/` for manual review.
- [`di-effect repo cleanup artifacts`][implementation-cleanup] leaves `var/` untouched unless
  `--include-var` is set; use that flag only when intentional cleanup is required. Even with
  `--include-var`, cleanup preserves live runtime projections under `var/system/`, `var/tools/`, and
  the canonical completion projection under `var/artifacts/completions/`.
- [`di-effect repo check artifacts backup-residue`][implementation-backup-residue] shares the
  cleanup target set for disposable `var/cache/`, `var/reports/`, `var/tmp/`, and empty
  artifact-class roots, so closeout gates do not leave test/report/cache residue behind.

[implementation-backup-residue]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/backup_residue.py
[implementation-cleanup]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifacts/cleanup.py
[implementation-control]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[implementation-dev]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/dev.py
[implementation-governance]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/governance.py
[implementation-optional-groups]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/optional_groups.py
[implementation-semantic]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/naming/semantic.py
[implementation-tools-state]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/tools_state.py
[implementation-var-state]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/layout/normalization/var_state.py
[policy-repo-root-layout]: ../../../.config/tooling/repo/repo_root_layout.toml
[policy-semantic-naming]: ../../../.config/tooling/repo/semantic_naming.toml
