# Release Notes - di-effect v0.3.0

- **Release Date**: 2026-02-20
- **Git Tag**: v0.3.0
- **Merge Commit**: caa78c5

______________________________________________________________________

## 🎉 Overview

This release represents a **complete architectural refactor** of the di-effect
ecosystem, establishing a production-ready dependency injection and effect
system with 30 packages across 5 tiers.

This is a **breaking release** requiring migration from previous versions.
See [Migration Guide](../ssot/guides/usage/02_MIGRATION_GUIDE.md) for details.

______________________________________________________________________

## 🏛️ Architecture Principles

### Dao -> Fa -> Shu -> Yong Layered Architecture

```
Dao (道)  → First Principles: SSOT, MECE, DRY, SOLID
Fa (法)   → Runtime Contracts: Result/Effect/Computation, DI graph, scope
Shu (术)  → Composition Tools: specs, adapters, utilities
Yong (用) → Solution Verticals: data platform, ML, AI, governance
```

**Core Invariant**: Fa (runtime) is the only execution engine. Shu and Yong compile into Fa; they do not add new runtime layers.

______________________________________________________________________

## 📦 Ecosystem Structure

### 30 Packages, 5 Tiers

#### **Tier 1 - Core Runtime**

- `di-effect-core`: Effect runtime + DI system

#### **Tier 2 - Domain Extensions** (11 packages)

- `di-effect-fp`: FP adapters (IO/State/Reader/Writer)
- `di-effect-data`: Pipeline DSL + metadata policy
- `di-effect-perf`: Performance/resilience extensions
- `di-effect-async`: Async helpers + scoped utilities
- `di-effect-validators`: Validation adapters
- `di-effect-test`: Pytest fixtures
- `di-effect-cli`: CLI adapters (rich/typer/tqdm)
- `di-effect-text`: Text helpers (inflection/humanize)
- `di-effect-security`: Security helpers (bcrypt/pyjwt/cryptography)
- `di-effect-serialization`: Serialization (orjson/msgpack)
- `di-effect-system`: System helpers (filelock)
- `di-effect-collections`: Collection helpers (bidict)

#### **Tier 3 - Integrations** (4 packages)

- `di-effect-web`: Request scope + ASGI/WSGI helpers
- `di-effect-db`: Session scope + Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB
- `di-effect-cloud`: boto3 helpers + credentials
- `di-effect-stream`: Message scope + Kafka/RabbitMQ

#### **Tier 4 - Advanced Extensions** (6 packages)

- `di-effect-distributed`: Dask/Ray helpers
- `di-effect-dataframe`: Pandas/Polars/Arrow IO
- `di-effect-reactive`: Observable adapters
- `di-effect-events`: Event sourcing (CQRS/event store)
- `di-effect-saga`: Saga orchestration
- `di-effect-observability`: OTel/Prometheus/structlog

#### **Tier 5 - Enterprise Scenarios** (5 packages)

- `di-effect-dataeng`: Data assets + transforms + quality
- `di-effect-governance`: Catalog/lineage (DataHub/OpenLineage)
- `di-effect-ai`: AI adapters (LangChain/LlamaIndex/MCP)
- `di-effect-api`: gRPC helpers
- `di-effect-orchestration`: Workflow engines (Airflow/Dagster/Prefect)

______________________________________________________________________

## 📊 Quality Metrics

### Test Coverage

- ✅ **96.31% line coverage** (target: 80%)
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
- ✅ Code quality report: `docs/ssot/guides/reference/08_CODE_QUALITY_REPORT.md`
- ✅ Benchmark guide: `tests/benchmarks/README.md`
- ✅ Migration guide: `docs/ssot/guides/usage/02_MIGRATION_GUIDE.md`

______________________________________________________________________

## ⚡ Performance Baselines

**Environment**: Python 3.14, Windows
**Benchmark Tool**: pytest-benchmark 4.0+

| Operation                   | Time        | Throughput | Status       |
| --------------------------- | ----------- | ---------- | ------------ |
| Singleton cache hit         | **5.7 μs**  | 174K ops/s | ⚡ Excellent |
| Simple resolution (2-level) | **39.6 μs** | 25K ops/s  | ✅ Good      |
| Deep resolution (5-level)   | **51.7 μs** | 19K ops/s  | ✅ Good      |
| Wide resolution (5-dep)     | **45.6 μs** | 22K ops/s  | ✅ Good      |

**Baseline Storage**: `var/benchmarks/Windows-CPython-3.14-64bit/`

**Running Benchmarks**:

```bash
# Separate from normal tests (resolves xdist conflict)
python -m pytest tests/benchmarks/ -o addopts="" --benchmark-only -v

# Save baseline
python scripts/benchmarks/baseline.py save my-baseline

# Compare against baseline
python scripts/benchmarks/compare.py --threshold 0.20
```

______________________________________________________________________

## 🔥 Breaking Changes

### Import Paths

All packages use new structure. Update imports:

```python
# Before (old structure)
from di_effect import ...

# After (new structure)
from di_effect_core import Result, Effect, Injector
from di_effect_data import pipeline, StepSpec
```

### DI DSL Binding

Explicit binding now required:

```python
# Before (implicit global)
from di_effect import di
@di.register
class Service: ...

# After (explicit binding)
from di_effect_core.dsl import di
injector = Injector()
di = di.use(injector)  # ← Required!
@di.register
class Service: ...
```

### Removed APIs

- ❌ `CircularDependencyError` → use `DependencyCycleError`
- ❌ Global `MapBackend` selection → pass explicitly
- ❌ Package-root re-exports in ai/api/dataeng/governance → import modules directly
- ❌ OpenAI legacy interfaces → use `client.chat.completions.create` only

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
- **Tests**: `tests/benchmarks/` (cache, compilation, resolution)
- **Scripts**: `scripts/benchmarks/baseline.py`, `compare.py`
- **Documentation**: `tests/benchmarks/README.md`

### Pre-commit Integration

Root artifact check prevents `.benchmarks/` in project root.

______________________________________________________________________

## 🐍 Python Compatibility

- **Supported**: Python 3.6 - 3.13
- **Tested**: Full matrix (py36, py37, py38, py39, py310, py311, py312, py313)
- **Default Dev**: Python 3.12
- **Compatibility Package**: `di-effect-compat` (backports + shims)

______________________________________________________________________

## 📚 Documentation Highlights

### SSOT Architecture

- **docs/ssot/README.md**: SSOT index and structure
- **docs/ssot/core/**: Core design documents (01-06)
- **docs/ssot/adr/**: Architecture Decision Records (ADR-001 to ADR-036)
- **docs/ssot/guides/**: Usage guides, reference, design patterns
- **docs/ssot/planning/**: Ecosystem plan, alignment checklist, progress tracking

### Key Guides

- **Quick Start**: `docs/ssot/core/00/01_QUICK_START.md`
- **Architecture**: `docs/ARCHITECTURE.md`
- **Migration**: `docs/ssot/guides/usage/02_MIGRATION_GUIDE.md`
- **Code Quality**: `docs/ssot/guides/reference/08_CODE_QUALITY_REPORT.md`
- **Data Platform**: `docs/ssot/guides/data-platform/` (15+ guides)

______________________________________________________________________

## 🚀 Installation

### Internal Installation (CFI Network)

**Option 1: Git Reference**

```bash
# Install core package
pip install git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core

# Install with extensions
pip install git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-data
```

**Option 2: Clone + Editable Install**

```bash
git clone ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git
cd di-effect
git checkout v0.3.0

# Install packages in development mode
pip install -e packages/di-effect-core
pip install -e packages/di-effect-data
```

**Option 3: Internal PyPI Mirror** (if configured)

```bash
pip install --index-url http://pypi.internal.cfi/simple/ di-effect-core==0.3.0
```

______________________________________________________________________

## 🔄 Migration from Previous Versions

### Step-by-step Migration

1. **Review Breaking Changes** (see above)

1. **Update Import Paths**

   ```python
   # Update all imports to new package structure
   from di_effect_core import Result, Effect, Injector
   from di_effect_data import pipeline
   ```

1. **Update DI Binding**

   ```python
   from di_effect_core.dsl import di
   injector = Injector()
   di = di.use(injector)  # Add this line
   ```

1. **Update Exception Names**

   ```python
   # Old: CircularDependencyError
   # New: DependencyCycleError
   from di_effect_core.exceptions import DependencyCycleError
   ```

1. **Test Thoroughly**

   ```bash
   pytest tests/ --cov --cov-report=term-missing
   ```

**Full Migration Guide**: `docs/ssot/guides/usage/02_MIGRATION_GUIDE.md`

______________________________________________________________________

## 📈 Statistics

```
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

This release represents months of architectural work, establishing a solid
foundation for enterprise-grade dependency injection and effect systems in
Python.

**Architecture Committee**: Core design and review
**Development Team**: Implementation and testing
**CFI Data Foundation**: Infrastructure and support

______________________________________________________________________

## 🔗 Resources

- **Repository**: ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git
- **GitLab**: http://192.168.64.101:18086/cfi-data-foundation/di-effect
- **Documentation**: `docs/README.md`
- **SSOT Index**: `docs/ssot/README.md`
- **Issue Tracker**: GitLab Issues (internal)

______________________________________________________________________

## 📝 Changelog

Full changelog: [CHANGELOG.md](CHANGELOG.md)

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>
