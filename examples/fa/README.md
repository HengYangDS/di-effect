# Fa (法) - Runtime Contracts

Core runtime contracts: Result, Effect, Computation, Injector, Concurrency.

## Overview

The **Fa** layer defines the fundamental runtime semantics:

1. **Result[E, T]**: Error handling without exceptions
2. **Effect[R, E, T]**: Deferred computation with dependencies
3. **Computation[R, E, T]**: Policy wrapper for execution
4. **Injector**: Dependency resolution and lifecycle
5. **Concurrency**: ThreadSafe and Async execution

**Architecture Reference**: [01_LAYERS_DSL.md](../../docs/ssot/core/01/01_LAYERS_DSL.md)

---

## Learning Order

### 1. Result Contract (`01_result/`)
Start here - understand error handling

- `01_basics.py`: Success/Failure, is_success/is_failure
- `02_composition.py`: map, flat_map, railway-oriented programming
- `03_error_boundaries.py`: Result as boundary marker

### 2. Injector Contract (`04_injector/`)
Core DI system

- `01_registration.py`: Service registration with Inject[T]
- `02_scopes.py`: SINGLETON vs TRANSIENT
- `03_lifecycle.py`: Factory functions and hooks

### 3. Concurrency Model (`05_concurrency/`)
Thread-safe and async execution

- `01_threadsafe.py`: ThreadSafeInjector
- `02_async.py`: AsyncInjector

---

## Key Principles

From ADR-002 (Five-Layer Effect Architecture):

- **Result** carries business failures
- **Exceptions** carry platform failures
- **Injector** manages dependency graphs
- **Scopes** control service lifetime
- **Concurrency** models are explicit

---

## Next Steps

After completing Fa examples:
1. Move to [Shu Layer](../shu/README.md) for composition tools
2. See [Yong Layer](../yong/README.md) for application scenarios
