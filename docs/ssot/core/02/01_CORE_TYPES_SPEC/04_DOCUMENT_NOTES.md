# 02 Document Notes

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [02 Core Type System Specification](../01_CORE_TYPES_SPEC.md)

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
