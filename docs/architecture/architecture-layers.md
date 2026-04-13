# Architecture Layers and Concurrency

- **Last Updated**: 2026-03-31
- **Status**: Active
- **Reference map**: [Core Documents Index](README.md)

Five-layer architecture, DSL design, concurrency model, core components, data flow, and module dependencies.

## Prerequisites

- Read [Quick Start Guide](framework-overview.md#quick-start) and
  [Examples and FAQ](framework-overview.md#examples-and-faq)
- Understand basic Monad and DI concepts
- **Version**: 6.1 Final (ADR-aligned)

______________________________________________________________________

## Document Notes

This document defines the complete DI + Effect framework architecture based on all ADR decisions.

**Key ADRs applied**:

- ADR-002: Five-Layer Effect Architecture
- ADR-010 + ADR-012: Concurrency model (Injector -> ThreadSafeInjector -> AsyncInjector)
- ADR-013: Progressive Execution Plan Compilation
- ADR-016: Cross-Injector Global Cache Strategy
- ADR-007: Framework Exceptions Taxonomy
- ADR-008: Backports Integration

______________________________________________________________________

## Section Index

This entry point keeps stable anchors and links to focused section files under the same-named section folder.

- [Architecture Overview](architecture-layers/architecture-overview.md)
- [Five-Layer Architecture](architecture-layers/five-layer-architecture.md)
- [Concurrency Model](architecture-layers/concurrency-model.md)
- [Core Components](architecture-layers/core-components.md)
- [Data Flow and DSL](architecture-layers/data-flow-and-dsl.md)
- [Module Dependencies and Extensions](architecture-layers/module-dependencies-and-extensions.md)
