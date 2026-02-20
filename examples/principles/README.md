# Principles Layer (道)

**Architecture Layer**: Principles / Dao (道) - First Principles and Invariants

## Overview

The Principles layer documents the foundational design principles and invariants that guide di-effect's architecture. This layer contains no executable code, only reference documentation.

## Core Principles

### 1. SSOT (Single Source of Truth)
- Every design decision documented in ADRs
- Immutable, versioned data structures
- Clear ownership and boundaries

### 2. MECE (Mutually Exclusive, Collectively Exhaustive)
- Clear separation between layers
- No overlapping responsibilities
- Complete coverage of concerns

### 3. DRY (Don't Repeat Yourself)
- Code reuse through composition
- Shared utilities in tools layer
- Policy-driven behavior

### 4. SOLID Principles
- Single Responsibility
- Open/Closed
- Liskov Substitution
- Interface Segregation
- Dependency Inversion

## Architecture Layers

```
Principles  →  First principles (this layer)
Contracts   →  Runtime contracts (Result, Effect, Injector)
Tools       →  Composition utilities (data DSL, connectors)
Solutions   →  Application scenarios (web services)
```

## Design Patterns

### Separation of Concerns
- **Spec/Plan/Runner**: Declaration vs execution
- **Policy/Mechanism**: What vs how
- **Contract/Implementation**: Interface vs behavior

### Composition Over Inheritance
- Effect combinators (map, flat_map, alt, zip)
- Result railway-oriented programming
- Injector dependency graphs

### Immutability
- Frozen attrs classes
- Immutable maps (pyrsistent)
- No mutable state in contracts

## Error Taxonomy

From ADR-028:

- **Business Errors**: Result[E, T] - expected failures
- **Platform Errors**: Exceptions - unexpected failures
- **Contract Violations**: ContractError - programming errors

## References

- [Architecture Overview](../../docs/ARCHITECTURE.md)
- [ADR Index](../../docs/ssot/adr/)
- [Design Guides](../../docs/ssot/guides/)

## Next Steps

After understanding principles:
1. Study [Contracts Layer](../contracts/) for runtime contracts
2. Build with [Tools Layer](../tools/) for composition
3. Apply in [Solutions Layer](../solutions/) for real applications
