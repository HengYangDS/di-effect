# Type System Specification

- **Last Updated**: 2026-03-31
- **Status**: Active
- **Reference map**: [Core Documents Index](README.md)

Core type system specification, layer-by-layer type definitions, advanced types, constraints, and generics.

## Prerequisites

- Read [Architecture Layers and DSL](architecture-layers.md)
- Understand basic monad concepts
- Familiar with Python type annotations
- **Version**: 6.1 Final (ADR-driven)

______________________________________________________________________

## Document Notes

This document defines the complete DI + Effect type system based on all ADR decisions.

**Key ADRs applied**:

- ADR-001: Core Data Structure Immutability
- ADR-002: Five-Layer Effect Architecture
- ADR-004: Injector.run Return Semantics
- ADR-017: Higher-Kinded Types Simulation
- ADR-007: Framework Exceptions Taxonomy
- ADR-008: Backports Integration
- ADR-023: Result Type Definition

**Implementation note**: Use `di_effect_compat.attrs.frozen` in code to keep slots safe across
Python 3.6-3.13; examples may show `@frozen` for brevity.

______________________________________________________________________

## Section Index

- [Effect and Monad Laws](type-system/effect-and-monad-laws.md)
- [Computation, Injector, and Supporting Types](type-system/computation-injector-and-supporting-types.md)
- [Core Spec and Generic Constraints](type-system/core-spec-and-generic-constraints.md)
