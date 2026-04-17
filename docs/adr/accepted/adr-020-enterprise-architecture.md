---
Status: stable
Date: 2026-04-14
---

# ADR-020: Enterprise Architecture and Ecosystem Layout

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Last Updated**: 2026-03-01
- **Decision Date**: 2026-01-26
- **Updated**: 2026-02-01
- **Latest Version**: 1.7
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Global / ecosystem
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines ecosystem layering and package boundaries; core semantics
> are unaffected; it applies to [di-effect-core](../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Keep core dependency-robust and focused, then place enterprise features in layered
> packages aligned to this layout.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Version History](#version-history)

---

## Background

Enterprise users need a dependency-robust core with optional extensions. A monolithic distribution
increases dependency risk, while a fragmented ecosystem can fracture documentation and support.

---

## Problem Statement

**Core Question**: How should the ecosystem be layered so the core remains independent and
dependency-robust while extensions remain discoverable and governed?

### First-Principles Requirements - Invariants

- **Core independence**: The core must run independently with curated stable dependencies.
- **Discoverability**: Extensions must be documented and versioned consistently.
- **App-layer minimization**: Minimal app workflow and patterns stay extension-free and
  deterministic.

### Functional Requirements

- Optional extension packages.
- Unified versioning and documentation.
- Governance for third-party integrations.
- Compatibility matrix across core and extensions.
- Extension contract versioning (hooks and public APIs).
- Compatibility boundary with a dedicated compat package
  ([ADR-032](adr-032-compatibility-base-boundary.md)).
- Minimal app workflow remains extension-free and testable.
- App-layer minimization patterns are documented and must remain valid
  ([Application-Layer Minimization Patterns - SSOT](../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot)
  and [Core Code Examples - Application Patterns](../../guides/usage/application-patterns.md)).

**Continued**:

- Adapter contracts enforce explicit scope, error boundaries, and optional dependency policy.

### Assumptions

- **Semantic versioning**: Core and extensions follow semantic versioning.
- **Entry points**: Plugins register via entry points
  ([ADR-025](adr-025-optional-dependencies.md)).
- **Doc index**: A central extension index is maintained in core docs.

### Non-Goals

- **Single-package delivery**: No monolithic bundle for all enterprise features.
- **Third-party governance**: External plugins are not certified by default.
- **Ops tooling**: Deployment pipelines and artifact repositories are out of scope.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

---

## Constraints

- **Core independence**: No mandatory extensions in the core package.
- **Hook-based extensibility**: Extensions integrate through hooks
  ([ADR-011](adr-011-observability-strategy.md),
  [ADR-027](adr-027-hook-contracts.md), [ADR-015](adr-015-opentelemetry.md)).
- **Dependency Versions**: Dependency ranges are SSOT in
  [pyproject.toml](../../../pyproject.toml).
- **Compat boundary**: Runtime backports and backend selection live in
  [`di-effect-compat`](../../../packages/di-effect-compat/README.md)
  ([ADR-032](adr-032-compatibility-base-boundary.md)).
- **Stdlib boundary**: Core does not depend on
  [`di-effect-stdlib`](../../../packages/di-effect-stdlib/README.md); stdlib depends on compat and
  may depend on core types.
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../pyproject.toml); avoid bespoke frameworks.
- **Dependency policy**: Curated dependencies are allowed; zero-dependency is not a design goal.

**Continued**:

- **Backports**: Allowed; typing-only backports use `typing_extensions`
  ([ADR-009](adr-009-type-variable-management.md)); runtime gaps use
  [ADR-008](adr-008-backports-integration.md).
- **Project Standard**: Use
  [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
  for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)](../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate)).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: A five-tier ecosystem layout with dedicated compat and stdlib foundations.

| Tier       | Role                                      | Examples                                                                                                                                                                                                                                                                                                                                                                         |
| ---------- | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Compat     | Runtime backports and backends            | [di-effect-compat](../../../packages/di-effect-compat/README.md)                                                                                                                                                                                                                                                                                                                 |
| Core       | Core kernel                               | [di-effect-core](../../../packages/di-effect-core/README.md)                                                                                                                                                                                                                                                                                                                     |
| Stdlib     | Optional utilities (no runtime semantics) | [di-effect-stdlib](../../../packages/di-effect-stdlib/README.md)                                                                                                                                                                                                                                                                                                                 |
| Extensions | Optional packages                         | [di-effect-observability](../../../packages/di-effect-adapters/src/di_effect_adapters/observability/__init__.py), [di-effect-core (dissolved)](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/__init__.py), [di-effect-data](../../../packages/di-effect-data/README.md), [di-effect-orchestration](../../../packages/di-effect-orchestration/README.md) |
| Ecosystem  | Third-party plugins                       | Industry adapters, partner tooling                                                                                                                                                                                                                                                                                                                                               |

**Notes**:

- Optional capabilities are grouped as extras defined in pyproject (for example config, validation,
  performance, immutables, parallel) to keep core focused and dependency-robust.
- Stdlib provides config/serde/logging utilities; core does not depend on stdlib; stdlib may depend
  on compat and core types.
- Extension packages should reuse existing dependencies (dynaconf, structlog, prometheus,
  opentelemetry, networkx) rather than reimplementing stacks.
- Extension packages follow semantic versioning and publish compatibility ranges for core versions.
- Compatibility backports and backend selectors live in
  [`di-effect-compat`](../../../packages/di-effect-compat/README.md); core depends on compat
  directly ([ADR-032](adr-032-compatibility-base-boundary.md)).

---

## Rationale

### Monolithic Distribution

- **Strengths**: Single install.
- **Constraints**: High dependency weight and audit burden.

### Layered Ecosystem - Selected

- **Strengths**: Focused core, controlled optionality, clear governance.
- **Constraints**: Requires documentation discipline.

---

## Selection Guidance

- Keep optional capability dependencies out of the core import path; use the optional loader
  ([ADR-025](adr-025-optional-dependencies.md)).
- Release extensions as separately versioned packages.
- Provide a single index of supported extensions.
- Use [di-effect-stdlib](../../../packages/di-effect-stdlib/README.md) for shared utilities
  (config/serde/logging); keep core free of stdlib dependencies.
- Prefer extras-based installation for optional dependencies shared by core/stdlib; use separate
  packages for large integrations.
- Keep app-layer minimization patterns aligned with [Enterprise
  Positioning](../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot)
  and [Code Examples](../../guides/usage/code-examples.md); do not add facades or implicit
  scanning.

### Derivation Steps - From Invariants to Design

1. Core independence -> layered ecosystem.
1. Discoverability -> extension index and governance.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Compat["Compat package"]
 direction TB
 CompatPkg["di-effect-compat"]:::boundary
 end
 subgraph Core["Core package"]
 direction TB
 Kernel["di-effect-core"]:::core
 end
 subgraph Stdlib["Stdlib package"]
 direction TB
 StdlibPkg["di-effect-stdlib"]:::boundary
 end
 subgraph Extensions["Extensions"]
 direction TB
 Obs["Observability"]:::boundary
 Perf["Performance"]:::boundary
 Orchestration["Orchestration"]:::boundary
 end
 subgraph Ecosystem["Ecosystem"]
 direction TB
 Vendors["Vendor adapters"]:::user
 Partners["Partner tooling"]:::user
 end
 CompatPkg --> Kernel --> StdlibPkg --> Extensions --> Ecosystem
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Core remains dependency-robust and does not depend on stdlib or extensions;
stdlib and extensions may depend on core/compat and integrate via hooks and explicit extras.

---

## Impact Assessment

### Advantages

- **Supply chain control**: Core remains dependency-robust (curated stable dependencies).
- **Ecosystem growth**: Extensions can evolve independently.

### Risks and Mitigations

| Risk                       | Impact           | Level  | Mitigation                                  |
| -------------------------- | ---------------- | ------ | ------------------------------------------- |
| Fragmented docs            | Confusion        | Medium | Central extension index and version matrix  |
| Extension quality variance | Maintenance risk | Medium | Reference implementations and certification |

---

## Alternatives

| Option                 | Assessment           | Conclusion  |
| ---------------------- | -------------------- | ----------- |
| All-in-one package     | Heavy dependencies   | Not adopted |
| Fully community-driven | Uncontrolled quality | Not adopted |

---

## References

- **[ADR-002](adr-002-effect-five-layer.md)**: Five-layer effect architecture
- **[ADR-011](adr-011-observability-strategy.md)**: Observability strategy
- **[ADR-015](adr-015-opentelemetry.md)**: OpenTelemetry integration
- **[ADR-025](adr-025-optional-dependencies.md)**: Optional dependencies
- **[ADR-032](adr-032-compatibility-base-boundary.md)**: Compatibility base boundary

---

## Appendix

### Design Prototypes - Representative Examples

#### Extension Index Sketch - Format Illustrative, Entries SSOT

```python
EXTENSIONS = {
    # Tier 2: Domain extensions
    "fp": {
        "package": "di-effect-core (collections.fp)",
        "tier": 2,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "data": {
        "package": "di-effect-data",
        "tier": 2,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "validators": {
        "package": "di-effect-stdlib (validators)",
        "tier": 2,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    "perf": {
        "package": "di-effect-core (dissolved)",
        "tier": 2,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "async": {
        "package": "di-effect-core (runtime.async_)",
        "tier": 2,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "test": {
        "package": "di-effect-test",
        "tier": 2,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    "cli": {
        "package": "di-effect-cli",
        "tier": 2,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    "text": {
        "package": "di-effect-stdlib (text)",
        "tier": 2,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    "security": {
        "package": "di-effect-security",
        "tier": 2,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "serialization": {
        "package": "di-effect-stdlib (serialization)",
        "tier": 2,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "system": {
        "package": "di-effect-stdlib (sys_)",
        "tier": 2,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    "collections": {
        "package": "di-effect-stdlib (collections.bidict)",
        "tier": 2,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    # Tier 3: Integrations
    "web": {
        "package": "di-effect-core (runtime.invocation.web)",
        "tier": 3,
        "dependencies": ["core", "compat", "stdlib"],
        "min_core": "1.x",
    },
    "db": {
        "package": "di-effect-db",
        "tier": 3,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "cloud": {
        "package": "di-effect-cloud",
        "tier": 3,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "stream": {
        "package": "di-effect-orchestration (streaming)",
        "tier": 3,
        "dependencies": ["core", "compat", "stdlib"],
        "min_core": "1.x",
    },
    # Tier 4: Advanced extensions
    "distributed": {
        "package": "di-effect-data (distributed)",
        "tier": 4,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    "dataframe": {
        "package": "di-effect-data (dataframe)",
        "tier": 4,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    "reactive": {
        "package": "di-effect-orchestration (reactive)",
        "tier": 4,
        "dependencies": ["core"],
        "min_core": "1.x",
    },
    "observability": {
        "package": "di-effect-observability",
        "tier": 4,
        "dependencies": ["core", "stdlib"],
        "min_core": "1.x",
    },
    "events": {
        "package": "di-effect-orchestration (events)",
        "tier": 4,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "saga": {
        "package": "di-effect-orchestration (saga)",
        "tier": 4,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    # Tier 5: Enterprise scenarios
    "orchestration": {
        "package": "di-effect-orchestration",
        "tier": 5,
        "dependencies": ["core", "compat", "data"],
        "min_core": "1.x",
    },
    "dataeng": {
        "package": "di-effect-data (dataeng)",
        "tier": 5,
        "dependencies": ["core", "compat", "dataframe"],
        "min_core": "1.x",
    },
    "governance": {
        "package": "di-effect-governance",
        "tier": 5,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "ai": {
        "package": "di-effect-ai",
        "tier": 5,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "api": {
        "package": "di-effect-core (runtime.invocation.api)",
        "tier": 5,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
}
```

Notes:

- Extension index is a SSOT for supported packages and compatibility.
- If an extension exposes extras, align them to optional groups in pyproject (SSOT).
- Stdlib modules (config/serde/logging) live in `di-effect-stdlib` and are not listed in the
  extension index.
- See [Ecosystem Plan (Monorepo + Extensions)](../../planning/ecosystem/eco-001-ecosystem-plan.md) for the full
  package panorama.

#### Compatibility Matrix Sketch - Illustrative Only

```text
core 1.2.x -> obs 0.9.x, config 0.6.x
core 1.3.x -> obs 1.0.x, config 0.7.x
```

Notes:

- Publish a compatibility matrix in docs to reduce integration risk.
- Breaking hook changes require a major version bump in extensions.

---

## Version History

| Version | Date       | Change                                                         |
| ------- | ---------- | -------------------------------------------------------------- |
| 1.7     | 2026-02-01 | Refresh extension index dependencies (compat/stdlib alignment) |
| 1.6     | 2026-01-29 | Reinforce curated dependency policy and app-layer minimization |
| 1.5     | 2026-01-26 | Add compat tier and adapter contract constraints               |
| 1.4     | 2026-01-26 | Promote to Accepted; confirm extension index SSOT              |
| 1.0     | 2026-01-22 | Initial ecosystem draft                                        |
