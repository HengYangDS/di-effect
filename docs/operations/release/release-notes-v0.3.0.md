---
Status: stable
Date: 2026-04-14
---

# Release Notes - di-effect v0.3.0

- **Status**: Active
- **Last Updated**: 2026-04-18
- **Release Date**: 2026-02-20
- **Git Tag**: v0.3.0
- **Merge Commit**: caa78c5

## 🎉 Overview

This release represents a **complete architectural refactor** of the di-effect ecosystem,
establishing a production-ready dependency injection and effect system with 30 packages across 5
tiers.

This is a **breaking release** requiring migration from previous versions. See
[Migration Guide](../../guides/usage/migration-guide.md) for details.

---

## Package impact summary

Package READMEs link back to the central release hub, so this table is the fast path when you need
package-scoped context without scattering release history back into package roots.

| Package                                                                          | Impact     | Scan first                                                                 |
| -------------------------------------------------------------------------------- | ---------- | -------------------------------------------------------------------------- |
| [`di-effect-core`](../../../packages/di-effect-core/README.md)                   | Major      | runtime/DI reset, explicit `di = di.use(injector)`, explicit `MapBackend`  |
| `di-effect-foundation`                                                           | Medium     | compatibility boundary, explicit submodule imports, backport ownership     |
| [`di-effect-stdlib`](../../../packages/di-effect-stdlib/README.md)               | Medium     | optional utility layer, casting/logging/resource helper alignment          |
| [`di-effect-data`](../../../packages/di-effect-data/README.md)                   | Major      | pipeline DSL, runtime IO, AdapterContext, quality catalog, graph inference |
| [`di-effect-surface`](../../../packages/di-effect-surface/README.md)             | Medium     | request/web/gRPC/MCP transport helpers, MCP client surface                 |
| [`di-effect-adapters`](../../../packages/di-effect-adapters/README.md)           | Major      | SQL/session/storage/cloud/cache adapters as canonical integration host     |
| [`di-effect-orchestration`](../../../packages/di-effect-orchestration/README.md) | Major      | workflow/stream/saga surfaces plus Airflow/Dagster/Prefect adapters        |
| [`di-effect-observability`](../../../packages/di-effect-observability/README.md) | Medium     | structured logging and JSON formatter hardening                            |
| [`di-effect-governance`](../../../packages/di-effect-governance/README.md)       | Medium     | DataHub/OpenLineage governance adapters                                    |
| [`di-effect-ai`](../../../packages/di-effect-ai/README.md)                       | Medium     | LangChain/LlamaIndex/MCP adapters and narrowed OpenAI interface            |
| [`di-effect-cli`](../../../packages/di-effect-cli/README.md)                     | Medium     | local human/agent CLI surface aligned to the new package structure         |
| [`di-effect-tooling`](../../../packages/di-effect-tooling/README.md)             | Major      | policy runner, docs validation, package build/install/release workflow     |
| [`di-effect-test`](../../../packages/di-effect-test/README.md)                   | Supporting | fixture/proof surface aligned to the release train                         |
| [`di-effect-security`](../../../packages/di-effect-security/README.md)           | Supporting | security helper surface aligned to the release train                       |
| [`di-effect-contracts`](../../../packages/di-effect-contracts/README.md)         | Medium     | provider-neutral event and transition contracts in the unified release     |

---

## 🏛️ Architecture Principles

### Tao -> Contracts -> Tools -> Applications Layered Architecture

```text
Tao          -> First Principles: SSOT, MECE, DRY, SOLID
Contracts    -> Runtime Contracts: Result/Effect/Computation, DI graph, scope
Tools        -> Composition Tools: specs, adapters, utilities
Applications -> Solution Verticals: data platform, ML, AI, governance
```

**Core Invariant**: The contract layer is the only execution engine. Tooling and application layers
compile into the contract layer; they do not add new runtime layers.

---

## 📦 Ecosystem Structure

### Packages, 5 Tiers

#### **Tier 1 - Core Runtime**

- [`di-effect-core`](../../../packages/di-effect-core/README.md): Effect runtime + DI system

#### **Tier 2 - Domain Extensions + Core Computation** (5 packages + absorbed runtime surfaces)

- [`di-effect-core`](../../../packages/di-effect-core/README.md): IO/State/Reader/Writer computation
  algebra
- [`di-effect-data`](../../../packages/di-effect-data/README.md): Pipeline DSL + generic data
  contracts + dataframe/lakehouse helpers
- Runtime cache/resilience surfaces: now owned by
  [`di-effect-core`](../../../packages/di-effect-core/README.md),
  [`di-effect-stdlib`](../../../packages/di-effect-stdlib/README.md), and
  [`di-effect-adapters`](../../../packages/di-effect-adapters/README.md)
- [`di-effect-test`](../../../packages/di-effect-test/README.md): Pytest fixtures
- [`di-effect-cli`](../../../packages/di-effect-cli/README.md): CLI adapters (rich/typer/tqdm)
- [`di-effect-security`](../../../packages/di-effect-security/README.md): Security helpers
  (bcrypt/pyjwt/cryptography)

#### **Tier 3 - Integrations** (3 canonical packages)

- [`di-effect-surface`](../../../packages/di-effect-surface/README.md): Request scope + ASGI/WSGI +
  gRPC/MCP transport helpers
- [`di-effect-adapters`](../../../packages/di-effect-adapters/README.md): Session scope + SQL/DB
  adapters + object-store/cloud helpers
- [`di-effect-orchestration`](../../../packages/di-effect-orchestration/README.md): Message scope +
  Kafka/RabbitMQ

#### **Tier 4 - Advanced Extensions** (6 packages)

- [`di-effect-data`](../../../packages/di-effect-data/README.md): Dask/Ray distributed compute
  helpers
- [`di-effect-data`](../../../packages/di-effect-data/README.md): Dataframe IO + dataframe/lakehouse
  helpers
- [`di-effect-orchestration`](../../../packages/di-effect-orchestration/README.md): Observable
  adapters
- event surfaces (`di-effect-contracts`, `di-effect-orchestration`, `di-effect-adapters`): Event
  sourcing (CQRS/event store)
- [`di-effect-orchestration`](../../../packages/di-effect-orchestration/README.md): Saga
  orchestration
- [`di-effect-observability`](../../../packages/di-effect-observability/README.md):
  OTel/Prometheus/structlog

#### **Tier 5 - Enterprise Scenarios** (5 packages)

- [`di-effect-data`](../../../packages/di-effect-data/README.md): Platform connectors + data runtime
  projections
- [`di-effect-governance`](../../../packages/di-effect-governance/README.md): Catalog/lineage
  (DataHub/OpenLineage)
- [`di-effect-ai`](../../../packages/di-effect-ai/README.md): AI adapters (LangChain/LlamaIndex/MCP)
- [`di-effect-orchestration`](../../../packages/di-effect-orchestration/README.md): Workflow engines
  (Airflow/Dagster/Prefect)

---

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

  - SSOT documentation validation (anchors, versions, language-boundary scan)
  - Tier dependency boundaries
  - Internal import consistency
  - BOM/encoding checks
  - Root artifact guards
  - Module layout validation

### Documentation

- ✅ **157 SSOT markdown files** with complete alignment
- ✅ Quality tooling inventory:
  [`docs/_generated/quality_tooling_inventory.md`][registry-quality-tooling-inventory]
- ✅ Benchmark guide: [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md)
- ✅ Migration guide: [`docs/guides/usage/migration-guide.md`](../../guides/usage/migration-guide.md)

---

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

di-effect test benchmarks -- -v

# Save baseline

di-effect test benchmark baseline save my-baseline

# Compare against baseline

di-effect test benchmark compare --threshold 0.20
```

---

## 🔥 Breaking Changes

### Import Paths

All packages use new structure. Update imports:

```python
# Before (old structure)
from di_effect import Effect, Injector, Result

# After (new structure)
from di_effect_core.injector.variants.core import Injector
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.dsl.steps import pipeline
```

### DI DSL Binding

Explicit binding now required:

```python
# Before (implicit global)
from di_effect import di


@di.register
class Service: ...


# After (explicit binding)
from di_effect_core.injector.variants.core import Injector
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

---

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
  [`tests/benchmarks/`](../../../tests/benchmarks) benchmark cases (cache, compilation, resolution)
- **Scripts**: `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py`
  ([implementation][proof-benchmark-baseline-implementation]),
  `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py`
  ([implementation][proof-benchmark-compare-implementation])
- **Documentation**: [`tests/benchmarks/README.md`](../../../tests/benchmarks/README.md)

### Pre-commit Integration

Root artifact check prevents `.benchmarks/` in project root.

---

## 🐍 Python Compatibility

- **Supported**: Python 3.6 - 3.13
- **Tested**: Full matrix (py36, py37, py38, py39, py310, py311, py312, py313)
- **Default Dev**: Python 3.12
- **Compatibility Package**: `di-effect-foundation` (backports + shims)

---

## 📚 Documentation Highlights

### SSOT Architecture

- **[docs/README.md](../../README.md)**: SSOT index and structure
- **[docs/architecture/README.md](../../architecture/README.md)**: Core design documents (01-06)
- **[docs/decisions/adr/README.md](../../decisions/adr/README.md)**: Architecture Decision Records
  (ADR-001 to ADR-036)
- **[docs/guides/README.md](../../guides/README.md)**: Usage guides, reference, design patterns
- **[docs/planning/README.md](../../planning/README.md)**: Ecosystem plan, alignment checklist,
  progress tracking

### Key Guides

- **Quick Start**:
  [`docs/architecture/framework-overview.md`](../../architecture/framework-overview.md)
- **Architecture**: [`docs/architecture/README.md`](../../architecture/README.md)
- **Migration**: [`docs/guides/usage/migration-guide.md`](../../guides/usage/migration-guide.md)
- **Code Quality**:
  [`docs/_generated/quality_tooling_inventory.md`][registry-quality-tooling-inventory]
- **Data Platform**: [`docs/guides/data-platform/README.md`](../../guides/data-platform/README.md)
  (15+ guides)

---

## 🚀 Installation

Replace the placeholder URLs below with the release asset mirror and package index published for
your environment.

### Option 1: Release Artifact (Canonical Release Surface)

```bash
di-effect repo package build --package di-effect-core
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

---

## 🔄 Migration from Previous Versions

### Step-by-step Migration

1. **Review Breaking Changes** (see above)
1. **Update Import Paths**

```python
# Update all imports to new package structure
from di_effect_core.injector.variants.core import Injector
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_data.pipeline.dsl.steps import pipeline
```

### Update DI Binding

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.runtime.di import di

injector = Injector()
di = di.use(injector)  # Add this line
```

### Update Exception Names

```python
# Old: CircularDependencyError
# New: DependencyCycleError
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
```

### Test Thoroughly

```bash
di-effect test run -- --cov --cov-report=term-missing
```

**Full Migration Guide**:
[docs/guides/usage/migration-guide.md](../../guides/usage/migration-guide.md)

---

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

---

## 🙏 Acknowledgments

This release represents months of architectural work, establishing a solid foundation for
enterprise-grade dependency injection and effect systems in Python.

**Architecture Committee**: Core design and review **Development Team**: Implementation and testing
**CFI Data Foundation**: Infrastructure and support

---

## 🔗 Resources

- **Repository**: `ssh://git@<git-host>/<group>/di-effect.git`
- **GitLab**: `<your-gitlab-project-url>`
- **Documentation**: [`docs/README.md`](../../README.md)
- **SSOT Index**: [`docs/README.md`](../../README.md)
- **Issue Tracker**: Your team's issue tracker / MR workflow

---

## 📝 Changelog

Full changelog: [CHANGELOG.md](../../../CHANGELOG.md)

[proof-benchmark-baseline-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py
[proof-benchmark-compare-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py
[registry-quality-tooling-inventory]: ../../_generated/quality_tooling_inventory.md
