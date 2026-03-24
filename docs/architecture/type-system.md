# Type System Specification

- **Last Updated**: 2026-03-24
- **Status**: Active

Core type system specification, layer-by-layer type definitions, advanced types, constraints, and generics.

---

## 02 This Document Covers

- Section 0. Layer 0: Result - explicit error boundary

- Section 1. Layer 1: Effect - pure composition

- Section 2. Layer 2: Computation - policy wrapper over Effect + dependencies

- Section 3. Layer 4: Injector - orchestration layer

- Section 4. Supporting types

---

## 02 Prerequisites

- Read [Architecture Layers and DSL](architecture-layers.md)

- Understand basic monad concepts

- Familiar with Python type annotations

- **Version**: 6.1 Final (ADR-driven)

---

## 02 Document Notes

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

---

## Section Index

This entry point keeps stable anchors and links to focused section files under the same-named section folder.

- [02 Layer 1: Effect and Monad Laws](type-system/01_effect-and-monad-laws.md)
- [02 Computation, Injector, and Supporting Types](type-system/02_computation-injector-and-supporting-types.md)
- [02 Core Type System Specification and Generic Constraints](type-system/03_core-spec-and-generic-constraints.md)

---

## 02 Layer 1: Effect and Monad Laws

Complete section: [02 Layer 1: Effect and Monad Laws](type-system/01_effect-and-monad-laws.md).

---

## 02 Computation, Injector, and Supporting Types

Complete section: [02 Computation, Injector, and Supporting Types](type-system/02_computation-injector-and-supporting-types.md).

---

## 02 Core Type System Specification and Generic Constraints

Complete section: [02 Core Type System Specification and Generic Constraints](type-system/03_core-spec-and-generic-constraints.md).

---

## 02 Layer 1: Effect - pure composition

Complete section: [02 Layer 1: Effect and Monad Laws](type-system/01_effect-and-monad-laws.md#02-layer-1-effect---pure-composition).

---

## 02 Layer 2: Computation - policy wrapper over Effect + dependencies

Complete section: [02 Computation, Injector, and Supporting Types](type-system/02_computation-injector-and-supporting-types.md).

---

## 02 Layer 4: Injector - orchestration layer

Complete section: [02 Computation, Injector, and Supporting Types](type-system/02_computation-injector-and-supporting-types.md#02-layer-4-injector---orchestration-layer).

---

## 02 Supporting Types

Complete section: [02 Computation, Injector, and Supporting Types](type-system/02_computation-injector-and-supporting-types.md#02-supporting-types).

---

## 02 Core Type System Specification

Complete section: [02 Core Type System Specification and Generic Constraints](type-system/03_core-spec-and-generic-constraints.md#02-core-type-system-specification).

---

## 02 Type Constraints and Generics

Complete section: [02 Core Type System Specification and Generic Constraints](type-system/03_core-spec-and-generic-constraints.md#02-type-constraints-and-generics).
