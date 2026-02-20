# di-effect Examples

Comprehensive examples demonstrating di-effect's dependency injection and effect system.

## Quick Start

```bash
# Install core package
pip install -e packages/di-effect-core

# Run any example
python -m examples.01-basics.01_simple_di
```

## Learning Path

### 1. Basics (`01-basics/`)

Learn core DI concepts from scratch:

- **01_simple_di.py**: Manual service registration and resolution
- **02_inject_markers.py**: Automatic wiring with `Inject[T]` markers
- **03_scopes_singleton.py**: Shared instance pattern (SINGLETON)
- **04_scopes_transient.py**: Per-resolution instances (TRANSIENT)

**Start here** if you're new to di-effect.

### 2. Patterns (`02-patterns/`)

Master advanced patterns:

- **01_result_basics.py**: Explicit error handling with `Result[E, T]`
- **02_result_composition.py**: Railway-oriented programming with map/flat_map

**Continue here** after completing basics.

### 3. Real-World (`03-real-world/`)

Complete application examples:

- **01_order_processing.py**: Order system with validation, pricing, persistence

**Apply concepts** in realistic scenarios.

### 4. Data Platform (`data_platform/`)

Production quant/data platform examples (see [data_platform/README.md](data_platform/README.md)).

## Running Examples

### Method 1: Module execution (recommended)

```bash
python -m examples.01-basics.01_simple_di
python -m examples.02-patterns.01_result_basics
python -m examples.03-real-world.01_order_processing
```

### Method 2: Direct execution

```bash
python examples/01-basics/01_simple_di.py
```

## Next Steps

1. Complete [01-basics](01-basics/README.md)
2. Master [02-patterns](02-patterns/README.md)
3. Build with [03-real-world](03-real-world/README.md)
4. Read [Architecture](../docs/ARCHITECTURE.md)
