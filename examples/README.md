# di-effect Examples

Examples organized by the **four-layer architecture**: Principles → Contracts → Tools → Solutions.

## Architecture Map

```
Principles  → First principles and invariants (SSOT, MECE, DRY, SOLID)
Contracts   → Core runtime contracts (Result, Effect, Computation, DI, Concurrency)
Tools       → Composition utilities (compat, stdlib, data DSL, patterns)
Solutions   → Application scenarios (data platform, web services, microservices)
```

**Chinese Names**: Dao (道) → Fa (法) → Shu (术) → Yong (用)

**Reference**: [Architecture Overview](../docs/ARCHITECTURE.md) | [Architecture Guide](../docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md)

---

## Quick Start

```bash
# Install core
pip install -e packages/di-effect-core

# Test all core examples (no extra dependencies)
python -m examples.test_runner

# Test with dependency checking
python -m examples.test_runner_full

# Run individual examples
python -m examples.quickstart.basic_di
python -m examples.contracts.result.basics
python -m examples.tools.patterns.factory_pattern
```

**Test Status**: ✅ **40/40 examples passing** (100% coverage)
- Runnable: 17/17 ✅
- Importable: 23/23 ✅

---

## Learning Paths

### Path 1: Core Runtime (Contracts Layer)

**For**: Understanding di-effect's runtime contracts

1. **Result Contract** (`contracts/result/`)
   - Error handling without exceptions
   - Composition with map/flat_map
   - Error boundaries

2. **Injector Contract** (`contracts/injector/`)
   - Service registration and resolution
   - Scopes (SINGLETON, TRANSIENT)
   - Lifecycle management

3. **Concurrency** (`contracts/concurrency/`)
   - ThreadSafe injector
   - Async dependency injection

**Start here** if you're new to di-effect.

### Path 2: Composition Tools (Tools Layer)

**For**: Building with di-effect DSLs and utilities

1. **Data DSL** (`tools/data/`)
   - Spec/Plan/Runner architecture
   - Pipeline composition

2. **Patterns** (`tools/patterns/`)
   - Factory pattern
   - Decorator pattern

**Continue here** after mastering Contracts layer.

### Path 3: Solutions (Solutions Layer)

**For**: Real-world applications

1. **Data Platform** (`solutions/data_platform/`)
   - Batch processing
   - CDC/PIT transformations
   - Governance

2. **Web Services** (`solutions/web_services/`)
   - Flask integration
   - FastAPI integration

**Apply concepts** in production scenarios.

---

## Directory Structure

```
examples/
├── quickstart/             # Getting started (5 examples)
├── principles/             # First principles and design patterns
├── contracts/              # Core runtime contracts
│   ├── result/             # Result[E, T] - 2 examples
│   ├── effect/             # Effect[R, E, T] - 1 example
│   ├── computation/        # Computation[R, E, T] - 1 example
│   ├── injector/           # DI graph and scopes - 2 examples
│   └── concurrency/        # Async injector example
├── tools/                  # Composition tools
│   ├── data/               # Data platform DSL (PipelineSpec, Mermaid)
│   ├── connectors/         # Database/stream factories
│   ├── io/                 # DataFrame I/O
│   └── cli_plugin/         # CLI plugin example
└── solutions/              # Solution scenarios
    ├── data_platform/      # Production examples (CDC, PIT, governance, ingestion, etc.)
    └── web_services/       # WSGI integration
```

---

## Architecture Alignment

Each example demonstrates:

- **Clear layer boundary**: Which layer it belongs to
- **Contract adherence**: How it uses core contracts
- **Composition**: How layers build on each other
- **SSOT principles**: Single source of truth

---

## Running Examples

### Core Examples (No Extra Dependencies)

All core examples work with only `di-effect-core`:

```bash
# Test all core examples
python -m examples.test_runner

# Or run individually
python -m examples.contracts.injector.registration
python -m examples.contracts.result.basics
python -m examples.quickstart.basic_di
python -m examples.tools.patterns.factory_pattern
```

### Tools & Solutions Examples (Require Additional Packages)

Some examples require additional packages:

```bash
# Install additional packages
pip install -e packages/di-effect-data      # For tools/data examples
pip install -e packages/di-effect-dataframe # For tools/io examples
pip install -e packages/di-effect-db        # For tools/connectors examples
pip install -e packages/di-effect-web       # For solutions/web_services

# Then run with dependency checking
python -m examples.test_runner_full
```

See [TESTING.md](TESTING.md) for detailed test matrix and dependency information.

---

## Next Steps

1. Read [Architecture Guide](../docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md)
2. Complete [Contracts Layer Examples](contracts/README.md)
3. Build with [Tools Layer](tools/)
4. Deploy [Solutions](solutions/)

---

## Design Principles

From [Architecture](../docs/ARCHITECTURE.md):

1. **Immutable, versioned core data structures**
2. **Compatibility-first** (Python 3.6-3.13)
3. **Clear boundaries** between core and extensions
4. **SSOT documentation** for all design decisions

---

## Layer Descriptions

### Principles Layer
First principles, invariants, and design patterns. Reference documentation for architectural decisions (ADRs).

### Contracts Layer
Core runtime contracts that define behavior:
- **Result[E, T]**: Business error boundaries
- **Effect[R, E, T]**: Deferred computation with dependencies
- **Computation[R, E, T]**: Policy wrapper for execution
- **Injector**: Dependency graph resolution
- **Concurrency**: ThreadSafe and Async execution models

### Tools Layer
Composition utilities built on contracts:
- **compat**: Python version compatibility
- **stdlib**: Standard library extensions
- **data**: Spec/Plan/Runner DSL
- **patterns**: Reusable composition patterns

### Solutions Layer
Complete application scenarios:
- **data_platform**: Reference implementation (batch, CDC/PIT, governance)
- **web_services**: HTTP service integrations
- **microservices**: Distributed system patterns
