# Changelog

- **Status**: Active
- **Last Updated**: 2026-06-05

All notable changes to the di-effect monorepo will be documented in this file.

- **Reference map**: [Release Hub](docs/operations/release/README.md)

## How to read this file

- Package roots do not keep local release-history-like files (`CHANGELOG.md`, `HISTORY.md`,
  `NEWS.md`, `RELEASE_HISTORY.md`, and similar); every package README points here.
- Start with the `Package impact summary` block in `Unreleased` or a tagged release when you want
  package-scoped release context first.
- The detailed sections below remain grouped by change type (`Breaking`, `Changed`, `Fixed`, and so
  on) so release notes stay compact without reopening package-local histories.

---

## [Unreleased]

### Package impact summary

- [`di-effect-tooling`](packages/di-effect-tooling/README.md) and
  [`di-effect-cli`](packages/di-effect-cli/README.md): OpenSpec lifecycle, policy gates,
  work-tracking runtime readiness, CI publication controls, CLI help locks, terminal architecture
  contracts, and agent-harness governance all continue to converge on tracked, test-backed
  mechanisms.
- [`di-effect-core`](packages/di-effect-core/README.md),
  [`di-effect-stdlib`](packages/di-effect-stdlib/README.md), and the runtime package train: no
  public runtime API break is introduced by these governance changes; Python 3.12 remains the
  runtime floor while 3.13 and 3.14 remain portability lanes.
- Repository guidance surfaces, OpenSpec specs, skills, rules, host projections, and generated DocOS
  artifacts now carry stronger projection and formatting checks so release-facing docs stay in sync
  with the governed source surfaces.

### Changed

- OpenSpec validation now requires active proposal facets to be covered by machine-readable
  capability profiles and aggregate contract tests, reducing the chance that lifecycle proposals
  rely on prose-only intent.
- Terminal architecture governance now publishes full terminal IR-family records and role membrane
  records as explicit contracts instead of leaving those concepts recoverable only from blueprint
  prose.
- Agent-harness governance now records deferred maintenance questions and harness status artifact
  posture as explicit, test-backed decisions with OpenSpec coverage and generated surface-map
  updates.
- Rules, guidance, and host projection surfaces gained stricter link-label, taxonomy, and projection
  checks, including AI Assistant rule projection governance and markdown formatting protection for
  archived OpenSpec specs.

### Fixed

- Removed residual MCP auth-token fallback options from work-tracking command surfaces and refreshed
  the CLI help contract lock so command snapshots match the canonical runtime behavior.
- Removed GitLab CI skip alias residue from pipeline publication helpers and added residue checks so
  break-glass publication remains explicit instead of relying on deprecated aliases.
- Refreshed DocOS catalog metadata, OpenSpec taxonomy output, semantic identifier review entries,
  and generated policy artifacts after governed surface changes so pre-push and hosted CI gates
  prove the same repository state.

---

## [0.4.0] - 2026-05-14

### Package impact summary

- [`di-effect-tooling`](packages/di-effect-tooling/README.md) and
  [`di-effect-cli`](packages/di-effect-cli/README.md): major governance and operator runtime
  convergence across task worktree lifecycle, control-plane readiness, MCP bootstrap scope, closeout
  auditing, hosted CI repair, and decision-record automation.
- [`di-effect-core`](packages/di-effect-core/README.md),
  [`di-effect-data`](packages/di-effect-data/README.md), and
  [`di-effect-orchestration`](packages/di-effect-orchestration/README.md): no new runtime API break
  is introduced by the release cut; the release train version and internal dependency floors advance
  together to `0.4.0`.
- [`di-effect-surface`](packages/di-effect-surface/README.md),
  [`di-effect-adapters`](packages/di-effect-adapters/README.md),
  [`di-effect-ai`](packages/di-effect-ai/README.md),
  [`di-effect-governance`](packages/di-effect-governance/README.md),
  [`di-effect-observability`](packages/di-effect-observability/README.md),
  [`di-effect-security`](packages/di-effect-security/README.md),
  [`di-effect-test`](packages/di-effect-test/README.md),
  [`di-effect-stdlib`](packages/di-effect-stdlib/README.md), `di-effect-foundation`, and
  [`di-effect-contracts`](packages/di-effect-contracts/README.md): release metadata and internal
  dependency floors are aligned to the same `0.4.0` train.

### Changed

- Decision-record governance now has registry-backed family discovery, generated ADR/DEC indexes,
  dependency maps, coverage matrices, changelog projections, review reports, transaction-backed
  update helpers, and stricter decision-version guard behavior.
- Control-plane coordination now bounds high-cardinality Chronicle payloads, supports explicit
  compaction, preserves stale peer-state evidence without rewriting source rows, and fails closed on
  dirty peer worktrees or mutation-disabled markers.
- Task-worktree closeout now distinguishes landed, retained, preserved, dirty, and residual local
  state; clean manually reviewed residual task worktrees require explicit preservation before
  deletion.
- Task-worktree post-create responsibilities are split by concrete role, and default worktree
  creation initializes control-plane state without implicitly syncing MCP clients or preparing the
  MCP venv.
- Onboarding, architecture, runbook, package metadata, generated registry, and OpenSpec docs are
  reworked around the current tracked SSOT and local-first operator workflow.

### Fixed

- Hosted CI, GitLab-local, pre-push, docs, gitleaks, shfmt, markdown, and Python 3.6 portability
  lanes were hardened so local and hosted proof paths use the same tracked command surfaces.
- Post-checkout MCP convergence no longer creates missing repo-local MCP targets as a side effect of
  ordinary branch checkout.
- Decision authoring and conflict tests now seed the tracked decision-family registry instead of
  relying on implicit directory discovery.
- Release and docs checks exclude local-only generated catalog navigation residue, preventing stale
  ignored files from producing documentation warnings.
- Worktree parsing handles older Git/Python lanes where `git worktree list --porcelain` omits lock
  metadata by falling back to linked worktree admin files.

### Release

- Advanced all tracked package versions, repo-root tooling metadata, regenerated package
  requirements, and internal release-train dependency floors from `0.3.1` to `0.4.0`.

---

## [0.3.1] - 2026-04-18

### Package impact summary

- [`di-effect-tooling`](packages/di-effect-tooling/README.md) and
  [`di-effect-cli`](packages/di-effect-cli/README.md): major operator-facing convergence around
  work-tracking env parsing, host-env bootstrap, command surfaces, and policy surfaces.
- [`di-effect-data`](packages/di-effect-data/README.md): major runtime contract tightening; IR
  emission is now always on for pipeline compile/export flows.
- [`di-effect-core`](packages/di-effect-core/README.md): breaking DSL/runtime alias cleanup; callers
  must move to canonical `di.pure`, `di.use`, and `flat_map` surfaces.
- [`di-effect-surface`](packages/di-effect-surface/README.md),
  [`di-effect-adapters`](packages/di-effect-adapters/README.md), and
  [`di-effect-orchestration`](packages/di-effect-orchestration/README.md): transport, session, and
  source naming is tightened around canonical `api_source`, session scope, and `module` semantics.
- Repo operator surface: bootstrap-safe local environment setup now converges on
  `di-effect env apply`, `di-effect env install`, and `di-effect env python --ensure`; repo-local
  `uv` / Poetry style setup is no longer a primary documented path.

### Breaking

- Removed public historical work-tracking env helper APIs and the public historical-provider env
  parser surface; no public second-authority env parser remains supported.
- IR emission is mandatory; removed `DI_EFFECT_IR_MODE`, IR mode switching, and `ir.mode` envelope
  field. IR artifacts always attach to pipeline compile/export.
- Removed session alias APIs: `tenant_scope`, `enter_session_scope`, and `enter_tenant_scope`
  (session scope only).
- Removed DI DSL alias helpers `di.value` and `di.bind`; use `di.pure` and `di.use`.
- Removed `Effect.bind` alias; use `flat_map` (operators remain).
- Removed IO spec alias `http_source`; use `api_source`.
- Removed perf alias `fuse_maps_async`; use `fuse_maps_sync`.
- Removed DolphinDB `dolphindb_module` parameter; use `module`.
- Removed deprecated matrix runner; use `di-effect test matrix --envlist py36,py37`.
- Removed test matrix gating in the test harness.
- Renamed non-canonical artifact path lint to `check_noncanonical_artifact_paths.py`; cache envs are
  now `DI_EFFECT_ARTIFACT_PATHS_CACHE` / `DI_EFFECT_ARTIFACT_PATHS_CACHE_PATH`.
- control-plane agent configs are TOML-only; JSON config loading removed (convert JSON configs to
  TOML manually).
- Removed the retired resource-root alias; use `DI_EFFECT_RESOURCE_ROOTS`.
- Integration bootstrap envs renamed to `MYSQL_BOOTSTRAP_USERS` and `DOLPHINDB_BOOTSTRAP_PASSWORDS`.
- Default IR CAS root moved to `var/artifacts/ir-cas` (override with `DI_EFFECT_IR_CAS_ROOT`).
- Removed the retired bootstrap recipe printer; use `di-effect env apply` for full host-env
  convergence and `di-effect env install` when only requirements installation is needed.

### Changed

- Historical work-tracking runtime readiness, bootstrap env normalization, MCP template rendering,
  repo-local env overlay loading, and tools env alias generation now share one typed internal config
  resolution path.
- `di-effect env install` now rides the same canonical requirements-management logic, so clean
  interpreters can resolve lockfile-backed installs without loading the shared CLI runtime first.
- Command-surface shells no longer keep compatibility-only private helper aliases once tracked
  callers have moved; package owners now hold the real helper coverage.
- The canonical host-env substrate now self-hosts from `di_effect_tooling.repo.host_env.contract`
  and `di_effect_tooling.repo.host_env.runtime.reconciliation`; the public surface is
  `di-effect env ...`, and `just env-help` no longer points at retired bootstrap tool aliases.
- `di-effect env python --ensure` now ensures interpreter availability and the locked dev
  requirements proof before printing the canonical interpreter path.
- The tracked host-env substrate no longer installs `requirements-dev.txt` implicitly from a
  repo-local env file; `env apply` now materializes the canonical `pixi` environment, writes a
  shared requirements-sync proof, and `env doctor` validates that proof for the current
  lock/interpreter.
- Removed compatibility-only `di_effect_tooling.repo.commands.env.host_env_contract`; tracked code
  and tests now import the package-owned host-env contract helpers directly.
- Public onboarding, runbook, and README environment surfaces now converge on the tracked canonical
  host env; repo-local `uv` / `pip + venv` / Poetry dev bootstrap flows are no longer documented as
  primary development setup.
- `di_effect_tooling.cli.runtime_support.entrypoint` now defers `click` and `typer` imports until
  CLI-only paths actually touch them, so repo-local validation helpers can load without pulling CLI
  frameworks into minimal proof environments.
- Removed repo policy alias residue `layered_defaults_policy.py`, `internal_imports_policy.py`, and
  `check_layered_defaults.py`; use the canonical action-profile and import-boundary contract
  surfaces only.

---

## [0.3.0] - 2026-02-20

### Package impact summary

- [`di-effect-core`](packages/di-effect-core/README.md): the runtime, DI, computation, and graph
  foundation was reset around the new package structure and explicit binding model.
- `di-effect-foundation` and [`di-effect-stdlib`](packages/di-effect-stdlib/README.md):
  compatibility/backport and optional utility surfaces were narrowed into explicit capability
  modules.
- [`di-effect-data`](packages/di-effect-data/README.md): pipeline DSL, runtime IO, data quality
  catalog, graph projection, and runtime helper surfaces became first-class release subjects.
- [`di-effect-surface`](packages/di-effect-surface/README.md),
  [`di-effect-adapters`](packages/di-effect-adapters/README.md), and
  [`di-effect-orchestration`](packages/di-effect-orchestration/README.md): these became the
  canonical integration hosts for transport, data access, and workflow/stream execution.
- [`di-effect-observability`](packages/di-effect-observability/README.md),
  [`di-effect-governance`](packages/di-effect-governance/README.md), and
  [`di-effect-ai`](packages/di-effect-ai/README.md): higher-tier observability, governance, and AI
  adapters joined the same release train.
- [`di-effect-cli`](packages/di-effect-cli/README.md),
  [`di-effect-tooling`](packages/di-effect-tooling/README.md),
  [`di-effect-test`](packages/di-effect-test/README.md),
  [`di-effect-security`](packages/di-effect-security/README.md), and
  [`di-effect-contracts`](packages/di-effect-contracts/README.md): supporting CLI, automation,
  proof, security, and provider-neutral contract surfaces were aligned to the same architectural
  reset.

### Architecture

This release represents a **complete architectural refactor** establishing the production-ready
di-effect ecosystem with 30 packages across 5 tiers.

#### Core Principles (Tao -> Contracts -> Tools -> Applications)

- **Tao**: First principles and invariants (SSOT, MECE, DRY, SOLID)
- **Contracts**: Runtime contracts (Result/Effect/Computation, DI graph, scope)
- **Tools**: Composition tools (specs, adapters, utilities)
- **Applications**: Solution verticals (data platform, ML, AI, governance)

#### Ecosystem Structure

- **Tier 1 (Core)**: di-effect-core - runtime engine
- **Tier 2 (Domain)**: 11 packages (fp, data, perf, async, validators, test, cli, text, security,
  serialization, system, collections)
- **Tier 3 (Integration)**: 3 canonical packages (surface/adapters/orchestration)
- **Tier 4 (Advanced)**: 6 packages (distributed/dataframe/reactive/events/saga/observability)
- **Tier 5 (Enterprise)**: 5 packages (dataeng/governance/ai/api/orchestration)

### Quality Metrics

- ✅ **96.31% test coverage** (1436 tests, all passing)
- ✅ **Zero ruff lint issues** (422 files checked)
- ✅ **Zero mypy type errors**
- ✅ **Zero complexity warnings**
- ✅ **27 automated policy gates** (all passing)

### Performance Baselines (Python 3.12, Windows)

- Singleton cache hit: **5.7 μs** (174K ops/s)
- Simple resolution (2-level): **39.6 μs** (25K ops/s)
- Deep resolution (5-level): **51.7 μs** (19K ops/s)
- Wide resolution (5-dep): **45.6 μs** (22K ops/s)

### Documentation

- **157 SSOT markdown files** with complete alignment
- Testing strategy: [`docs/guides/reference/testing-strategy.md`][implementation-testing-strategy]
- Benchmark guide: [`tests/benchmarks/README.md`](tests/benchmarks/README.md)
- Migration guide: [`docs/guides/usage/migration-guide.md`](docs/guides/usage/migration-guide.md)

### Added (v0.3.0 specific)

- Core helper `context_builder` for scope bindings.
- Core parsing helpers for shared string/JSON parsing.
- Core helper for shared map-backend conversion.
- Root artifact guard for non-canonical cache/report outputs (SSOT-23).
- Tools state guard to keep [`tools/`](tools/README.md) config-only (SSOT-24).
- Tools state normalization helper for moving runtime data into `var/tools/` (RUN-52).
- Orchestration adapters for Dagster, Prefect, and DolphinScheduler.
- Shared orchestration export helpers for adapter implementations.
- Orchestration optional availability helpers for Airflow/Dagster/Prefect/DolphinScheduler.
- AI adapters for LangChain, LlamaIndex, and MCP tooling.
- MCP client helper in di-effect-surface.
- di-effect-data runtime helpers (`AdapterContext`, `unwrap_result`).
- Built-in data quality check catalog in di-effect-data (row_count/schema/drift).
- Governance adapters for DataHub/OpenLineage (optional).
- Event adapters for Kafka/Postgres (optional).
- Minimal WSGI service example with di-effect web request scoping.
- WSGI smoke-test runner and integration coverage for the example service.
- Assembly dependency gate to enforce SSOT package boundaries.
- Internal import gate to ensure declared dependencies match code usage.
- BOM gate to prevent encoding drift in sources and docs.
- Optional dependency gate now scans require_optional usage.
- Policy runner script consolidates SSOT and dependency gates.
- Coverage cases for dict casting edge paths (empty iterable + invalid pairs).
- Doc validation scripts for SSOT docs (anchors, version history, language-boundary scan, counts,
  architecture).

### Changed

- Web/stream/db scope helpers now use `context_builder`.
- Persistent map conversion is centralized via `di_effect_foundation.runtime.map_backend`.
- Airflow adapter export now uses shared orchestration helpers.
- Airflow adapter now uses the shared orchestration optional loader.
- Optional dependency import error handling is centralized via
  `di_effect_core.optional.require_optional`.
- AdapterContext now lives in `di_effect_data.runtime` (imports updated).
- gRPC optional dependency resolution now targets the `grpcio` distribution.
- Web adapter header normalization now uses stdlib header mapping helpers.
- Perf parallel helpers now use a module-level callable for joblib compatibility.
- stdlib casting now accepts iterable key/value pairs when casting to dict.
- Perf caching now uses a shared cache-hit resolver for consistent behavior.
- compat patch imports now use explicit submodule paths (no package-level import indirection).
- package imports now use explicit submodule paths to avoid package-level aggregation.
- stdlib parsing helpers now live in `di_effect_core.config.parse` (no stdlib re-export).
- PipelineSpec/Builder now infer edges from step `inputs/outputs`, merging with explicit edges
  before falling back to linear chaining.
- PipelineBuilder edges/connect/fanout accept step references (callables or StepSpec) to reduce name
  duplication.
- Observability logging now safe-encodes event payloads/context for structured output.
- Observability JSON formatter now safe-encodes data objects before serialization.
- Data platform PoC examples now rely on edge inference from inputs/outputs where applicable
  (reduced edge duplication).
- Ecosystem plan dependency tables now reflect compat/stdlib usage across tiers.
- Internal package dependencies aligned with actual imports (add compat where used, drop unused
  deps).
- Benchmark baseline refreshed on Python 3.13.
- Cycle detection measurement now excludes import overhead for steadier timing.
- Policy runner now regenerates the policy appendix from the in-repo registry.
- SSOT docs are maintained in-repo; upstream tooling and flags removed.
- Policy runner now enforces SSOT doc checks (anchors, version history, language-boundary scan,
  counts, architecture).
- Env bootstrap and layout now route virtualenvs under `var/venvs` (root `.venv`/`venv` guarded).
- Policy registry JSON export now skips rewrites when unchanged.
- Computation now carries `map_backend_selection` and rebuilds metadata/dep maps with explicit
  backend selection.
- Global MapBackend selection and stdlib config registries were removed; pass
  selections/sources/loaders explicitly.
- DI DSL binding is explicit: `di.use(...)` now returns a bound facade; assign it (e.g.,
  `di = di.use(injector)`) before `@di.register`, `di.resolve`, or `di.run`.

### Fixed

- Fix orchestration minimal example annotations to avoid runtime NameError for PipelineSpec.
- Restore module docstrings after BOM cleanup to avoid SyntaxError in core/tests.
- Fix SSOT references to ecosystem plan to target the local planning doc.

### Breaking Changes

- **Complete architectural refactor** from previous versions
- All import paths updated to new package structure
- DI DSL binding now explicit: `di = di.use(injector)` required before usage
- Global MapBackend selection removed; pass selections explicitly
- `CircularDependencyError` removed; use `DependencyCycleError` exclusively
- Package-root re-exports removed in ai/api/dataeng/governance; import modules directly
- OpenAI adapter supports only `client.chat.completions.create` interface

### Benchmark Infrastructure

- ✅ Restored benchmark tests (9/9 passing)
- Storage: `var/benchmarks/` (no root artifacts)
- Separate execution from normal tests (resolves xdist conflict)
- Comprehensive documentation: [`tests/benchmarks/README.md`](tests/benchmarks/README.md)
- Baseline management scripts:
  `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py`
  ([implementation][implementation-benchmark-baseline]),
  `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py`
  ([implementation][implementation-benchmark-compare])

### Python Compatibility

- **Supported**: Python 3.6-3.13
- **Tested**: Python 3.6-3.13 (full matrix in [`tox.ini`](tox.ini))
- **Default dev**: Python 3.12

---

## [0.2.0] - 2026-01-31

### Added

- Core normalization helper `normalize_str_sequence` (SSOT for string sequences).
- Unified resilience guard chain in `di_effect_core.runtime.resilience.guard`.
- Tier 3 baseline packages: di-effect-surface, di-effect-adapters, di-effect-orchestration (scope
  helpers).
- Web request context builders for headers/ASGI/WSGI.
- Stream context builders for headers/message objects.
- DB transaction scope helpers (sync + async).
- Cloud boto3 session helper (optional dependency).

### Changed

- Data pipeline and metadata normalization now reuse core `normalize_str_sequence`.
- `RetryStrategy` is now immutable (`attrs.frozen`) with normalized `retry_on`.
- Hook emission and computation wrapper now short-circuit when no listeners are registered,
  improving hot-path performance.
- Execution plans now pre-split precompiled/lazy/dynamic dependencies for faster plan execution.
- Removed `CircularDependencyError` alias; use `DependencyCycleError` exclusively.
- Removed package-root re-exports in di-effect-ai/api/dataeng/governance; import modules directly.
- OpenAI adapter now supports only the new `client.chat.completions.create` interface.
- Version bump to 0.3.0 across packages.

### Fixed

- Event timestamps now use UTC-aware `now()` internally to avoid `datetime.utcnow` deprecation while
  preserving naive UTC output.

---

## [0.1.0] - 2026-01-28

### Added

- Core + extension packages in a single monorepo (core, compat, stdlib, fp, data, perf, async,
  observability, test, orchestration).
- SSOT docs under docs/ssot.
- Full test matrix support for Python 3.6-3.13 with 100% line and branch coverage.
- Benchmark runner and baseline comparison utilities.

### Changed

- Package dependency graph aligned to direct imports from di-effect-foundation (no re-export
  layers).
- Policy registry JSON and Policy DSL - Metadata Keys are generated from a single SSOT source.

### Fixed

- N/A (initial release).

[implementation-benchmark-baseline]: packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py
[implementation-benchmark-compare]: packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py
[implementation-testing-strategy]: docs/guides/reference/testing-strategy.md
