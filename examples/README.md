# di-effect Examples

Examples organized by the **Dao → Fa → Shu → Yong** architecture layers.

## Architecture Map

```
Dao (道) - Principles      → First principles, invariants (SSOT, MECE, DRY, SOLID)
Fa  (法) - Runtime         → Core contracts (Result, Effect, Computation, DI, Concurrency)
Shu (术) - Composition     → Tools and DSLs (compat, stdlib, data, patterns)
Yong (用) - Solutions      → Application scenarios (data platform, ML, web, microservices)
```

**Reference**: [Architecture Overview](../docs/ARCHITECTURE.md) | [Dao-Fa-Shu-Yong Guide](../docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md)

---

## Quick Start

```bash
# Install core
pip install -e packages/di-effect-core

# Run any example
python -m examples.fa.04_injector.01_registration
python -m examples.fa.01_result.01_basics
```

---

## Learning Paths

### Path 1: Core Runtime (Fa Layer)

**For**: Understanding di-effect's runtime contracts

1. **Result Contract** (`fa/01_result/`)
   - Error handling without exceptions
   - Composition with map/flat_map
   - Error boundaries

2. **Injector Contract** (`fa/04_injector/`)
   - Service registration and resolution
   - Scopes (SINGLETON, TRANSIENT)
   - Lifecycle management

3. **Concurrency** (`fa/05_concurrency/`)
   - ThreadSafe injector
   - Async dependency injection

**Start here** if you're new to di-effect.

### Path 2: Composition Tools (Shu Layer)

**For**: Building with di-effect DSLs

1. **Data DSL** (`shu/data/`)
   - Spec/Plan/Runner architecture
   - Pipeline composition

2. **Patterns** (`shu/patterns/`)
   - Factory pattern
   - Decorator pattern

**Continue here** after mastering Fa layer.

### Path 3: Solutions (Yong Layer)

**For**: Real-world applications

1. **Data Platform** (`yong/data_platform/`)
   - Batch processing
   - CDC/PIT transformations
   - Governance

2. **Web Services** (`yong/web_services/`)
   - Flask integration
   - FastAPI integration

**Apply concepts** in production scenarios.

---

## Directory Structure

```
examples/
├── dao/                    # Principles and design patterns
├── fa/                     # Core runtime contracts
│   ├── 01_result/         # Result[E, T]
│   ├── 02_effect/         # Effect[R, E, T]
│   ├── 03_computation/    # Computation[R, E, T]
│   ├── 04_injector/       # DI graph and scopes
│   └── 05_concurrency/    # ThreadSafe/Async
├── shu/                    # Composition tools
│   ├── compat/            # Python 3.6+ compatibility
│   ├── stdlib/            # Standard library extensions
│   ├── data/              # Data platform DSL
│   └── patterns/          # Composition patterns
└── yong/                   # Solution scenarios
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
- `core/`: Basic sync/async DI (being migrated to fa/)
- `orchestration/`: Pipeline DSL (being migrated to shu/)

---

## Running Examples

```bash
# By module (recommended)
python -m examples.fa.04_injector.01_registration

# Direct execution
python examples/fa/04_injector/01_registration.py

# With PYTHONPATH
export PYTHONPATH="packages/di-effect-core/src"
python examples/fa/04_injector/01_registration.py
```

---

## Next Steps

1. Read [Dao-Fa-Shu-Yong Overview](../docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md)
2. Complete [Fa Layer Examples](fa/README.md)
3. Build with [Shu Layer Tools](shu/README.md)
4. Deploy [Yong Layer Solutions](yong/README.md)

---

## Design Principles (Dao)

From [Architecture](../docs/ARCHITECTURE.md):

1. **Immutable, versioned core data structures**
2. **Compatibility-first** (Python 3.6-3.13)
3. **Clear boundaries** between core and extensions
4. **SSOT documentation** for all design decisions
