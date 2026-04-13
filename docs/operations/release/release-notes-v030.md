# Release Notes - di-effect v0.3.0

- **Status**: Active
- **Last Updated**: 2026-04-08
- **Release Date**: 2026-02-20
- **Git Tag**: v0.3.0
- **Merge Commit**: caa78c5

## 🎉 Overview

This release represents a **complete architectural refactor** of the di-effect ecosystem,
establishing a production-ready dependency injection and effect system with 30 packages across 5
tiers.

This is a **breaking release** requiring migration from previous versions. See
[Migration Guide](../../guides/usage/migration-guide.md) for details.

______________________________________________________________________

## 🏛️ Architecture Principles

### Dao -> Fa -> Shu -> Yong Layered Architecture

```text
Dao (道)  → First Principles: SSOT, MECE, DRY, SOLID
Fa (法)   → Runtime Contracts: Result/Effect/Computation, DI graph, scope
Shu (术)  → Composition Tools: specs, adapters, utilities
Yong (用) → Solution Verticals: data platform, ML, AI, governance
```

**Core Invariant**: Fa (runtime) is the only execution engine. Shu and Yong compile into Fa; they do
not add new runtime layers.

______________________________________________________________________

## 📦 Ecosystem Structure

### Packages, 5 Tiers

#### **Tier 1 - Core Runtime**

- [`di-effect-core`](../../../packages/di-effect-core/README.md): Effect runtime + DI system

#### **Tier 2 - Domain Extensions** (11 packages)

- [`di-effect-fp`](../../../packages/di-effect-fp/README.md): FP adapters (IO/State/Reader/Writer)
- [`di-effect-data`](../../../packages/di-effect-data/README.md): Pipeline DSL + metadata policy
- [`di-effect-perf`](../../../packages/di-effect-perf/README.md): Performance/resilience extensions
- [`di-effect-async`](../../../packages/di-effect-async/README.md): Async helpers + scoped utilities
- [`di-effect-validators`](../../../packages/di-effect-validators/README.md): Validation adapters
- [`di-effect-test`](../../../packages/di-effect-test/README.md): Pytest fixtures
- [`di-effect-cli`](../../../packages/di-effect-cli/README.md): CLI adapters (rich/typer/tqdm)
- [`di-effect-text`](../../../packages/di-effect-text/README.md): Text helpers (inflection/humanize)
- [`di-effect-security`](../../../packages/di-effect-security/README.md): Security helpers (bcrypt/pyjwt/cryptography)
- [`di-effect-serialization`](../../../packages/di-effect-serialization/README.md): Serialization (orjson/msgpack)
- [`di-effect-system`](../../../packages/di-effect-system/README.md): System helpers (filelock)
- [`di-effect-collections`](../../../packages/di-effect-collections/README.md): Collection helpers (bidict)

#### **Tier 3 - Integrations** (4 packages)

- [`di-effect-web`](../../../packages/di-effect-web/README.md): Request scope + ASGI/WSGI helpers
- [`di-effect-db`](../../../packages/di-effect-db/README.md): Session scope + Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB
- [`di-effect-cloud`](../../../packages/di-effect-cloud/README.md): boto3 helpers + credentials
- [`di-effect-stream`](../../../packages/di-effect-stream/README.md): Message scope + Kafka/RabbitMQ

#### **Tier 4 - Advanced Extensions** (6 packages)

- [`di-effect-distributed`](../../../packages/di-effect-distributed/README.md): Dask/Ray helpers
- [`di-effect-dataframe`](../../../packages/di-effect-dataframe/README.md): Pandas/Polars/Arrow IO
- [`di-effect-reactive`](../../../packages/di-effect-reactive/README.md): Observable adapters
- [`di-effect-events`](../../../packages/di-effect-events/README.md): Event sourcing (CQRS/event store)
- [`di-effect-saga`](../../../packages/di-effect-saga/README.md): Saga orchestration
- [`di-effect-observability`](../../../packages/di-effect-observability/README.md): OTel/Prometheus/structlog

#### **Tier 5 - Enterprise Scenarios** (5 packages)

- [`di-effect-dataeng`](../../../packages/di-effect-dataeng/README.md): Data assets + transforms + quality
- [`di-effect-governance`](../../../packages/di-effect-governance/README.md): Catalog/lineage (DataHub/OpenLineage)
- [`di-effect-ai`](../../../packages/di-effect-ai/README.md): AI adapters (LangChain/LlamaIndex/MCP)
- [`di-effect-api`](../../../packages/di-effect-api/README.md): gRPC helpers
- [`di-effect-orchestration`](../../../packages/di-effect-orchestration/README.md): Workflow engines (Airflow/Dagster/Prefect)

______________________________________________________________________

## 📊 Quality Metrics

### Test Coverage

- ✅ **96.31% line coverage** (target: 95% line / 90% branch)
- ✅ **1436 tests** (all passing, 1 deselected, zero skips)
- ✅ **Full Python 3.6-3.13 matrix** (tested via tox)

### Static Analysis

- ✅ **Zero ruff lint issues** (422 files checked)
- ✅ **Zero mypy type errors**
- ✅ **Zero complexity warnings** (C901)

### Policy Gates

- ✅ **27 automated checks** (all passing)

  - SSOT documentation validation (anchors, versions, CJK scan)
  - Tier dependency boundaries
  - Internal import consistency
  - BOM/encoding checks
  - Root artifact guards
  - Module layout validation

### Documentation

- ✅ **157 SSOT markdown files** with complete alignment
- ✅ Code quality report:
  [`docs/guides/reference/code-quality-report.md`](../../guides/reference/code-quality-report.md)
- ✅ Benchmark guide: [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md)
- ✅ Migration guide: [`docs/guides/usage/migration-guide.md`](../../guides/usage/migration-guide.md)

______________________________________________________________________

## ⚡ Performance Baselines

**Environment**: Python 3.12, Windows **Benchmark Tool**: pytest-benchmark 4.0+

| Operation                   | Time        | Throughput | Status       |
| --------------------------- | ----------- | ---------- | ------------ |
| Singleton cache hit         | **5.7 μs**  | 174K ops/s | ⚡ Excellent |
| Simple resolution (2-level) | **39.6 μs** | 25K ops/s  | ✅ Good      |
| Deep resolution (5-level)   | **51.7 μs** | 19K ops/s  | ✅ Good      |
| Wide resolution (5-dep)     | **45.6 μs** | 22K ops/s  | ✅ Good      |

**Baseline Storage**: `var/benchmarks/` (per run)

**Running Benchmarks**:

```bash
# Separate from normal tests (resolves xdist conflict)

python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only -v

# Save baseline

python -m scripts.benchmarks.baseline save my-baseline

# Compare against baseline

python -m scripts.benchmarks.compare --threshold 0.20
```

______________________________________________________________________

## 🔥 Breaking Changes

### Import Paths

All packages use new structure. Update imports:

```python
# Before (old structure)
from di_effect import Effect, Injector, Result

# After (new structure)
from di_effect_core.injector.core import Injector
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.steps import pipeline
```

### DI DSL Binding

Explicit binding now required:

```python
# Before (implicit global)
from di_effect import di


@di.register
class Service: ...


# After (explicit binding)
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di

injector = Injector()
di = di.use(injector)  # Required.


@di.register
class Service: ...
```

### Removed APIs

- ❌ `CircularDependencyError` → use `DependencyCycleError`
- ❌ Global `MapBackend` selection → pass explicitly
- ❌ Package-root re-exports in ai/api/dataeng/governance → import modules directly
- ❌ OpenAI previous interfaces → use `client.chat.completions.create` only

______________________________________________________________________

## 🧪 Benchmark Infrastructure

### Restored & Fixed

- ✅ **9/9 benchmark tests passing** (previously deleted by mistake)
- ✅ Fixed Inject marker issues
- ✅ Resolved xdist conflict (separate execution)
- ✅ Corrected storage path (no root artifacts)

### Implementation

- **Storage**: `var/benchmarks/` (URI: `file://./var/benchmarks`)
- **Execution**: Separate from normal tests via `-o addopts=""`
- **Tests**: [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md) plus
  [`tests/benchmarks/`](../../../tests/benchmarks/) benchmark cases (cache, compilation, resolution)
- **Scripts**:
  [`scripts/benchmarks/baseline.py`](../../../scripts/benchmarks/baseline.py),
  [`scripts/benchmarks/compare.py`](../../../scripts/benchmarks/compare.py)
- **Documentation**: [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md)

### Pre-commit Integration

Root artifact check prevents `.benchmarks/` in project root.

______________________________________________________________________

## 🐍 Python Compatibility

- **Supported**: Python 3.6 - 3.13
- **Tested**: Full matrix (py36, py37, py38, py39, py310, py311, py312, py313)
- **Default Dev**: Python 3.12
- **Compatibility Package**: [`di-effect-compat`](../../../packages/di-effect-compat/README.md) (backports + shims)

______________________________________________________________________

## 📚 Documentation Highlights

### SSOT Architecture

- **[docs/README.md](../../README.md)**: SSOT index and structure
- **[docs/architecture/README.md](../../architecture/README.md)**: Core design documents (01-06)
- **[docs/adr/README.md](../../adr/README.md)**: Architecture Decision Records (ADR-001 to ADR-036)
- **[docs/guides/README.md](../../guides/README.md)**: Usage guides, reference, design patterns
- **[docs/planning/README.md](../../planning/README.md)**: Ecosystem plan, alignment checklist, progress tracking

### Key Guides

- **Quick Start**: [`docs/architecture/framework-overview.md`](../../architecture/framework-overview.md)
- **Architecture**: [`docs/architecture/README.md`](../../architecture/README.md)
- **Migration**: [`docs/guides/usage/migration-guide.md`](../../guides/usage/migration-guide.md)
- **Code Quality**: [`docs/guides/reference/code-quality-report.md`](../../guides/reference/code-quality-report.md)
- **Data Platform**: [`docs/guides/data-platform/README.md`](../../guides/data-platform/README.md) (15+ guides)

______________________________________________________________________

## 🚀 Installation

Replace the placeholder URLs below with the release asset mirror and package index published for
your environment.

### Option 1: Release Artifact (Canonical Release Surface)

```bash
python -m scripts.run.run_package_build --package di-effect-core
python -m pip install var/artifacts/packages/di-effect-core/di_effect_core-0.3.0-py3-none-any.whl
```

The canonical build output root is `var/artifacts/packages/`, with a per-run inventory in
`var/artifacts/packages/build_manifest.json`.

### Option 2: Internal PyPI Mirror (if configured)

```bash
python -m pip install --index-url <your-package-index-url> "di-effect-core[all]==0.3.0"
```

Repo-local development still uses editable installs from the environment setup runbook; that is not
the release or deployment surface.

______________________________________________________________________

## 🔄 Migration from Previous Versions

### Step-by-step Migration

1. **Review Breaking Changes** (see above)
1. **Update Import Paths**

```python
# Update all imports to new package structure
from di_effect_core.injector.core import Injector
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_data.pipeline.steps import pipeline
```

### Update DI Binding

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di

injector = Injector()
di = di.use(injector)  # Add this line
```

### Update Exception Names

```python
# Old: CircularDependencyError
# New: DependencyCycleError
from di_effect_core.exceptions.cycle import DependencyCycleError
```

### Test Thoroughly

```bash
pytest tests/ --cov --cov-report=term-missing
```

**Full Migration Guide**: [docs/guides/usage/migration-guide.md](../../guides/usage/migration-guide.md)

______________________________________________________________________

## 📈 Statistics

```text
Files Changed: 1511
Insertions: +126,896
Deletions: -35,222
Commits: 593 (dev branch history)
Packages: 30
Test Suites: 30 unit + 5 integration
Total Tests: 1436
Coverage: 96.31%
Documentation Files: 157 (SSOT)
Policy Gates: 27
```

______________________________________________________________________

## 🙏 Acknowledgments

This release represents months of architectural work, establishing a solid foundation for
enterprise-grade dependency injection and effect systems in Python.

**Architecture Committee**: Core design and review **Development Team**: Implementation and testing
**CFI Data Foundation**: Infrastructure and support

______________________________________________________________________

## 🔗 Resources

- **Repository**: `ssh://git@<git-host>/<group>/di-effect.git`
- **GitLab**: `<your-gitlab-project-url>`
- **Documentation**: [`docs/README.md`](../../README.md)
- **SSOT Index**: [`docs/README.md`](../../README.md)
- **Issue Tracker**: Your team's issue tracker / MR workflow

______________________________________________________________________

## 📝 Changelog

Full changelog: [CHANGELOG.md](CHANGELOG.md)
