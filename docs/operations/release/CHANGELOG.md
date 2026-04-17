---
Status: stable
Date: 2026-04-14
---

# Changelog

- **Status**: Active
- **Last Updated**: 2026-04-17

All notable changes to the di-effect monorepo will be documented in this file.

- **Reference map**: [Release Index](README.md)

## [Unreleased]

### Breaking

- Removed public YouTrack env helper APIs `canonicalize_youtrack_env`,
  `apply_youtrack_mcp_fallbacks`, `derive_youtrack_base_url_from_mcp_url`, and
  `derive_youtrack_mcp_url_from_base_url`; use
  `di_effect_tooling.work_tracking.env_contract.resolve_youtrack_env_config()` as the only
  supported public YouTrack env parser.
- IR emission is mandatory; removed `DI_EFFECT_IR_MODE`, IR mode switching, and `ir.mode` envelope
  field. IR artifacts always attach to pipeline compile/export.
- Removed session alias APIs: `tenant_scope`, `enter_session_scope`, and `enter_tenant_scope`
  (session scope only).
- Removed DI DSL alias helpers `di.value` and `di.bind`; use `di.pure` and `di.use`.
- Removed `Effect.bind` alias; use `flat_map` (operators remain).
- Removed IO spec alias `http_source`; use `api_source`.
- Removed perf alias `fuse_maps_async`; use `fuse_maps_sync`.
- Removed DolphinDB `dolphindb_module` parameter; use `module`.
- Removed deprecated matrix runner; use `run_matrix_tests --envlist py36,py37`.
- Removed test matrix gating in the test harness.
- Renamed non-canonical artifact path lint to `check_noncanonical_artifact_paths.py`; cache envs are
  now `DI_EFFECT_ARTIFACT_PATHS_CACHE` / `DI_EFFECT_ARTIFACT_PATHS_CACHE_PATH`.
- control-plane agent configs are TOML-only; JSON config loading removed (convert JSON configs to TOML
  manually).
- Removed `DI_EFFECT_SCRIPTS_ROOTS` alias for resource roots; use `DI_EFFECT_RESOURCE_ROOTS`.
- Integration bootstrap envs renamed to `MYSQL_BOOTSTRAP_USERS` and `DOLPHINDB_BOOTSTRAP_PASSWORDS`.
- Default IR CAS root moved to `var/artifacts/ir-cas` (override with `DI_EFFECT_IR_CAS_ROOT`).
- Removed compatibility import alias `di_effect_dataeng.csv_utils`; use `di_effect_dataeng.csv_io`.
- Removed compatibility import alias `di_effect_perf.async_utils`; use `di_effect_perf.loop_resources`.
- Removed legacy bootstrap recipe printer `python -m scripts.env.bootstrap_env`; use
  `python -m scripts.env.manage_host_env` plus `python -m di_effect_cli.doctor env install` as the
  canonical local environment surfaces.

### Changed

- YouTrack runtime readiness, bootstrap env normalization, MCP template rendering, repo-local env
  overlay loading, and tools env alias generation now share one typed config resolution path via
  `resolve_youtrack_env_config()`.
- `python -m scripts.env.install_requirements` is now a stdlib-only entrypoint shell over the
  canonical requirements-management logic, so clean interpreters can resolve lockfile-backed
  installs without loading the shared CLI runtime first.
- Script entrypoint shells no longer keep compatibility-only private helper aliases once tracked
  callers have moved; package owners now hold the real helper coverage.
- The canonical host-env substrate now self-hosts from `di_effect_tooling.repo.env_contract` and
  `di_effect_tooling.repo.env_management`; `scripts.env.manage_host_env` is a thin stdlib wrapper
  and `just env-help` no longer points at retired bootstrap tool aliases.
- `python -m scripts.env.manage_host_env python --ensure` and
  `python -m di_effect_cli.doctor env python --ensure` now ensure interpreter availability only;
  full dependency convergence remains explicit through `env apply`.
- The tracked host-env substrate no longer installs `requirements-dev.txt` implicitly from
  `environment.yml`; `env apply` now writes a shared requirements-sync proof that `env doctor`
  validates for the current lock/interpreter.
- Removed compatibility-only `scripts.env.host_env_contract`; tracked code and tests now import the
  package-owned host-env contract helpers directly.
- Public onboarding, runbook, and README environment surfaces now converge on the tracked canonical
  host env; repo-local `uv` / `pip + venv` / Poetry dev bootstrap flows are no longer documented as
  primary development setup.
- `di_effect_tooling.cli.runtime` now defers `click` and `typer` imports until CLI-only paths
  actually touch them, so repo-local validation helpers can load without pulling CLI frameworks
  into minimal proof environments.
- Removed repo policy alias residue `layered_defaults_policy.py`, `internal_imports_policy.py`,
  and `check_layered_defaults.py`; use the canonical action-profile and import-boundary contract
  surfaces only.

### Fixed

- Markdown formatting now preserves valid leading YAML frontmatter before invoking `mdformat` and
  restores it afterward, preventing frontmatter corruption in the document lifecycle tooling.
- GitLab arm64 compatibility lanes for Python 3.7 and 3.8 now apply an aarch64-only constraints
  file that pins `duckdb==1.2.2`, avoiding fallback source builds and restoring deterministic
  legacy CI execution.

---

## [0.3.0] - 2026-02-20

### Architecture

This release represents a **complete architectural refactor** establishing the production-ready
di-effect ecosystem with 30 packages across 5 tiers.

#### Core Principles (Dao -> Fa -> Shu -> Yong)

- **Dao**: First principles and invariants (SSOT, MECE, DRY, SOLID)
- **Fa**: Runtime contracts (Result/Effect/Computation, DI graph, scope)
- **Shu**: Composition tools (specs, adapters, utilities)
- **Yong**: Solution verticals (data platform, ML, AI, governance)

#### Ecosystem Structure

- **Tier 1 (Core)**: di-effect-core - runtime engine
- **Tier 2 (Domain)**: 11 packages
  (fp/data/perf/async/validators/test/cli/text/security/serialization/system/collections)
- **Tier 3 (Integration)**: 4 packages (web/db/cloud/stream)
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
- Code quality report:
  [`packages/di-effect-tooling/docs/code-quality-report.md`](../../../packages/di-effect-tooling/docs/code-quality-report.md)
- Benchmark guide: [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md)
- Migration guide: [`docs/guides/usage/migration-guide.md`](../../guides/usage/migration-guide.md)

### Added (v0.3.0 specific)

- Core helper `context_builder` for scope bindings.
- Core parsing helpers for shared string/JSON parsing.
- Core helper `pmap_utils.to_pmap` for shared PMap conversion.
- Root artifact guard for non-canonical cache/report outputs (SSOT-23).
- Tools state guard to keep [`tools/`](../../../tools/README.md) config-only (SSOT-24).
- Tools state normalization helper for moving runtime data into `var/tools/` (RUN-52).
- Orchestration adapters for Dagster, Prefect, and DolphinScheduler.
- Shared orchestration export helpers for adapter implementations.
- Orchestration optional availability helpers for Airflow/Dagster/Prefect/DolphinScheduler.
- AI adapters for LangChain, LlamaIndex, and MCP tooling.
- MCP client helper in di-effect-core (runtime.invocation.api).
- di-effect-data runtime helpers (`AdapterContext`, `unwrap_result`).
- Built-in data quality check catalog in di-effect-data (dataeng) (row_count/schema/drift).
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
- Doc validation scripts for SSOT docs (anchors, version history, CJK scan, counts, architecture).

### Changed

- Web/stream/db scope helpers now use `context_builder`.
- PMap conversion is centralized via `di_effect_core.collections.pmap`.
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
- stdlib parsing helpers now live in `di_effect_core.config.parsing` (no stdlib re-export).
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
- Policy runner now enforces SSOT doc checks (anchors, version history, CJK scan, counts,
  architecture).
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
- Comprehensive documentation: [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md)
- Baseline management scripts:
  [`scripts/benchmarks/baseline.py`](../../../scripts/benchmarks/baseline.py),
  [`scripts/benchmarks/compare.py`](../../../scripts/benchmarks/compare.py)

### Python Compatibility

- **Supported**: Python 3.6-3.13
- **Tested**: Python 3.6-3.13 (full matrix in [`tox.ini`](../../../tox.ini))
- **Default dev**: Python 3.12

---

## [0.2.0] - 2026-01-31

### Added

- Core normalization helper `normalize_str_sequence` (SSOT for string sequences).
- Unified resilience guard chain in `di_effect_perf.resilience.guard`.
- Tier 3 baseline packages: di-effect-core (runtime.invocation.web), di-effect-db, di-effect-cloud, di-effect-orchestration (streaming) (scope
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

- Package dependency graph aligned to direct imports from di-effect-compat (no re-export layers).
- Policy registry JSON and Policy DSL - Metadata Keys are generated from a single SSOT source.

### Fixed

- N/A (initial release).
