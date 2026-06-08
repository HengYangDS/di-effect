---
Status: stable
Date: 2026-04-14
---

# Ecosystem Fragment Ledger

- **Status**: Archived
- **Last Updated**: 2026-06-09
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](eco-001-ecosystem-plan.md)

## Purpose

Preserve small historical ecosystem-plan fragments after their standalone files were compressed out
of the archive tree. This ledger is historical evidence only. Current package, architecture, and
runtime authority lives in active OpenSpec specs, ADR/DEC records, package docs, and guide surfaces.

## Goals

- Preserve the five-layer architecture as the only runtime engine.
- Absorb Field capabilities into core contracts with no facade or new runtime layers.
- Enable wide functionality via extensions without bloating core.
- Provide a migration path from prior systems.
- Define package boundaries that keep dependencies predictable.

## Non-goals

- Rewriting the final design documents.
- Forcing a single dependency profile for all users.
- Embedding heavy integration dependencies into core.

## Design SSOT Alignment

Core stayed aligned with the SSOT design set:

- [Framework Overview](../../../architecture/framework-overview.md)
- [Architecture Layers](../../../architecture/architecture-layers.md)
- [Type System](../../../architecture/type-system.md)
- [Implementation Reference](../../../architecture/implementation-reference.md)
- [Lifecycle and Diagnostics](../../../architecture/lifecycle-and-diagnostics.md)
- [Planning Boundary](../../../architecture/planning-boundary.md)
- [ADR Index](../../../decisions/adr/adr-index.md) and
  [Architecture Decision Records (ADR)](../../../decisions/adr/README.md)

Field capability absorption was recorded as a core breaking change accepted by ADR-031; alignment
across docs was required.

## Core Architecture Overview

Runtime layers:

- DSL layer (`di.*`)
- Layer 0: `Result[E, T]`
- Layer 1: `Effect[R, E, T]`
- Layer 2: `Computation[R, E, T]`
- Layer 3: dependency management with Registry and Scope
- Layer 4: Injector, including sync, thread-safe, and async forms

Historical core invariants:

- Immutability for core data structures
  ([ADR-001](../../../decisions/adr/accepted/adr-001-immutability.md)).
- Return data objects, do not print
  ([ADR-011](../../../decisions/adr/accepted/adr-011-observability-strategy.md)).
- No circular dependencies inside core.
- [TypeVar registry](../../../../packages/di-effect-core/src/di_effect_core/types.py) was
  centralized ([ADR-009](../../../decisions/adr/accepted/adr-009-type-variable-management.md)).
- Optional integrations were implemented as plugins, not hard dependencies
  ([ADR-015](../../../decisions/adr/accepted/adr-015-opentelemetry.md)).

## Observability Package Detail

Historical package: `di-effect-observability`

- Hook adapters for core events such as dependency resolve and scope enter/exit.
- OpenTelemetry integration for traces and metrics.
- Prometheus exporters.
- Structured logging adapters for `structlog`.

Core provided hook contracts and data payloads only; the extension owned exporters and sinks.

## Testing Package Detail

Historical package: `di-effect-test`

- Mock registry and injector fixtures.
- Result and Effect law checks.
- Concurrency regression tests for thread-safe and async injectors.
- Failure scenario matrix for DI graph cycles, missing dependencies, and timeouts.

## Functional and Data Package Detail

Historical computation placement:

- IO/State/Reader/Writer wrappers lived under `di_effect_core.computation`.
- Law checks validated core computation algebra correctness, including associativity and identity.

Historical data package placement:

- Pipeline DSL for data workflows; Reader-style composition came from `di_effect_core.computation`.
- DSL sugar for `extract_step`, `load_step`, `sql_step`, and `dolphindb_step` with metadata policy
  registry.
- Serialization hooks; validation integrated through core validation primitives and stdlib adapters.
- Canonical host for Pandas/Polars/Arrow helpers, CSV/Parquet/Feather IO, fsspec, Delta Lake, ETL
  workflows, data quality checks, BI integration, time-series systems, and platform IO connectors.

## Monorepo Layout

Historical suggested layout:

```text
packages/
  di-effect-core/
  di-effect-stdlib/
  di-effect-tooling/
  di-effect-data/
  di-effect-test/
  di-effect-observability/
  ... (other extensions)
docs/
examples/
tests/
packages/di-effect-tooling/src/di_effect_tooling/repo/commands/
```

Core documentation embedded final design documents under `docs/` as SSOT.

## Versioning and Release

Historical recommendation:

- Unified version across packages in early phases.
- Allow independent versions after stability.

Historical release flow:

1. Lint and type check per package.
1. Unit tests per package.
1. Integration tests for tier 3+ packages.
1. Publish core first, then extensions.

## Migration Guidance

Historical mapping guideline:

- Runtime + semantics -> `di-effect-core`
- Utilities -> `di-effect-stdlib`
- Field functionality -> `di-effect-core` contracts, with no facade
- Prior effect variants -> retired or moved to the package that owns their semantics

Historical compatibility policy:

- No forwarding-only layers.
- Migrations updated import paths directly to stdlib, third-party packages, or the concrete
  `di_effect_*` package that owned the behavior.

## Risk Register

| Risk                   | Impact                           | Mitigation                                                |
| ---------------------- | -------------------------------- | --------------------------------------------------------- |
| Core bloat             | Slower startup, larger footprint | Enforce stdlib split and extensions                       |
| DepKey confusion       | Mis-registered deps              | Explicit alias mapping rules                              |
| Scope semantics drift  | Runtime bugs                     | ADR update + tests for session scope                      |
| Observability coupling | Hidden deps                      | Keep exporters in extension packages                      |
| Compatibility sprawl   | Extra package overhead           | Keep Python 3.12 stdlib imports direct; no compat package |

## Open Decisions

Host-env residue collapse: `pixi` is now the selected repo authority for host-environment
materialization. Remaining work is to eliminate residue that still assumes conda semantics or
duplicates pixi-native capabilities. See [Modern Tooling Replacement Matrix][ref-1].

## Execution Roadmap Stages 0-5

Historical execution roadmap details live in the
[Ecosystem Plan Appendix](eco-005-ecosystem-plan-appendix.md).

[ref-1]: ../../../guides/reference/modern-tooling-replacement-matrix.md
