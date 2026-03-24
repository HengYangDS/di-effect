# Architecture Layers and Concurrency

- **Last Updated**: 2026-03-24
- **Status**: Active

Five-layer architecture, DSL design, concurrency model, core components, data flow, and module dependencies.

---

## 01 This Document Covers

- Section 1. Architecture overview

- Section 2. Five-layer architecture

- Section 3. Concurrency model

- Section 4. Core components

- Section 5. Data flow

---

## 01 Prerequisites

- Read [Quick Start Guide](framework-overview.md#00-quick-start) and
  [Examples and FAQ](framework-overview.md#00-examples-and-faq)

- Understand basic Monad and DI concepts

- **Version**: 6.1 Final (ADR-aligned)

---

## 01 Document Notes

This document defines the complete DI + Effect framework architecture based on all ADR decisions.

**Key ADRs applied**:

- ADR-002: Five-Layer Effect Architecture
- ADR-010 + ADR-012: Concurrency model (Injector -> ThreadSafeInjector -> AsyncInjector)
- ADR-013: Progressive Execution Plan Compilation
- ADR-016: Cross-Injector Global Cache Strategy
- ADR-007: Framework Exceptions Taxonomy
- ADR-008: Backports Integration

---

## Section Index

This entry point keeps stable anchors and links to focused section files under the same-named section folder.

- [01 Architecture Overview](architecture-layers/01_architecture-overview.md)
- [01 Five-Layer Architecture - User View, Three Segments](architecture-layers/02_five-layer-architecture.md)
- [01 Concurrency Model](architecture-layers/03_concurrency-model.md)
- [01 Core Components](architecture-layers/04_core-components.md)
- [01 Data Flow and Architecture Layers DSL](architecture-layers/05_data-flow-and-dsl.md)
- [01 Module Dependencies and Extensions](architecture-layers/06_module-dependencies-and-extensions.md)

---

## 01 Architecture Overview

Complete section: [01 Architecture Overview](architecture-layers/01_architecture-overview.md).

---

## 01 Five-Layer Architecture - User View, Three Segments

Complete section: [01 Five-Layer Architecture - User View, Three Segments](architecture-layers/02_five-layer-architecture.md).

---

## 01 Concurrency Model

Complete section: [01 Concurrency Model](architecture-layers/03_concurrency-model.md).

---

## 01 Core Components

Complete section: [01 Core Components](architecture-layers/04_core-components.md).

---

## 01 Data Flow and Architecture Layers DSL

Complete section: [01 Data Flow and Architecture Layers DSL](architecture-layers/05_data-flow-and-dsl.md).

---

## 01 Module Dependencies and Extensions

Complete section: [01 Module Dependencies and Extensions](architecture-layers/06_module-dependencies-and-extensions.md).

---

## 01 Data Flow

Complete section: [01 Data Flow and Architecture Layers DSL](architecture-layers/05_data-flow-and-dsl.md#01-data-flow).

---

## 01 Architecture Layers and DSL

Complete section: [01 Data Flow and Architecture Layers DSL](architecture-layers/05_data-flow-and-dsl.md#01-architecture-layers-and-dsl).
