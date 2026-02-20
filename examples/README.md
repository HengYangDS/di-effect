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

# Run any example
python -m examples.contracts.injector.01_registration
python -m examples.contracts.result.01_basics
```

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
├── principles/             # First principles and design patterns
├── contracts/              # Core runtime contracts
│   ├── result/            # Result[E, T]
│   ├── effect/            # Effect[R, E, T]
│   ├── computation/       # Computation[R, E, T]
│   ├── injector/          # DI graph and scopes
│   └── concurrency/       # ThreadSafe/Async
├── tools/                  # Composition tools
│   ├── compat/            # Python 3.6+ compatibility
│   ├── stdlib/            # Standard library extensions
│   ├── data/              # Data platform DSL
│   └── patterns/          # Composition patterns
└── solutions/              # Solution scenarios
    ├── data_platform/     # Reference scenario
    ├── web_services/      # Web integrations
    └── microservices/     # Microservice patterns
```

---

## Architecture Alignment

Each example demonstrates:

- **Clear layer boundary**: Which layer it belongs to
- **Contract adherence**: How it uses core contracts
- **Composition**: How layers build on each other
- **SSOT principles**: Single source of truth

---

## Legacy Examples

Production data platform examples remain in:
- `data_platform/`: A-share market data, CDC/PIT, governance
- `core/`: Basic sync/async DI (being migrated to contracts/)
- `orchestration/`: Pipeline DSL (being migrated to tools/)

---

## Running Examples

```bash
# By module (recommended)
python -m examples.contracts.injector.01_registration

# Direct execution
python examples/contracts/injector/01_registration.py

# With PYTHONPATH
export PYTHONPATH="packages/di-effect-core/src"
python examples/contracts/injector/01_registration.py
```

---

## Next Steps

1. Read [Architecture Guide](../docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md)
2. Complete [Contracts Layer Examples](contracts/README.md)
3. Build with [Tools Layer](tools/README.md)
4. Deploy [Solutions](solutions/README.md)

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
