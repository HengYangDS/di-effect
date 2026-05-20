---
id: ADR-020-enterprise-architecture
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.7
decision_changed: 2026-02-01
record_reviewed: 2026-05-13
summary: Enterprise Architecture and Ecosystem Layout
supersedes:
superseded_by:
links:
---

# ADR-020: Enterprise Architecture and Ecosystem Layout

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 1.7
- **Decision Change Date**: 2026-02-01
- **Record Review Date**: 2026-05-13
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
- [Decision Change Ledger](#decision-change-ledger)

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
- Python-portability boundary with a dedicated python portability package
  ([ADR-032](adr-032-python-portability-boundary.md)).
- Minimal app workflow remains extension-free and testable.
- App-layer minimization patterns are documented and must remain valid
  ([Application-Layer Minimization Patterns - SSOT][ref-1] and
  [Core Code Examples - Application Patterns][ref-2]).

**Continued**:

- Adapter contracts enforce explicit scope, error boundaries, and optional dependency policy.

### Assumptions

- **Semantic versioning**: Core and extensions follow semantic versioning.
- **Entry points**: Plugins register via entry points ([ADR-025](adr-025-optional-dependencies.md)).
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
  ([ADR-011](adr-011-observability-strategy.md), [ADR-027](adr-027-hook-contracts.md),
  [ADR-015](adr-015-opentelemetry.md)).
- **Dependency Versions**: Dependency ranges are SSOT in [pyproject.toml](../../../pyproject.toml).
- **Python-portability boundary**: Runtime backports and backend selection live in
  [`di-effect-foundation`](../../../packages/di-effect-foundation/README.md)
  ([ADR-032](adr-032-python-portability-boundary.md)).
- **Stdlib boundary**: Core does not depend on
  [`di-effect-stdlib`](../../../packages/di-effect-stdlib/README.md); stdlib depends on compat and
  may depend on core types.
- **Compatibility**: Python 3.12-3.14; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist`
  (see [tox.ini](../../../tox.ini)).
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../pyproject.toml); avoid
  bespoke frameworks.
- **Dependency policy**: Curated dependencies are allowed; zero-dependency is not a design goal.

**Continued**:

- **Backports**: Allowed; typing-only backports use `typing_extensions`
  ([ADR-009](adr-009-type-variable-management.md)); runtime gaps use
  [ADR-008](adr-008-backports-integration.md).
- **Project Standard**: Use [`di_effect_foundation.runtime.attrs.frozen`][ref-3] for simple value
  objects; no dataclasses ([Guidelines: Context + Rationale (Docs Mirror)][ref-4]).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: A five-tier ecosystem layout with dedicated compat and stdlib foundations.

| Tier       | Role                                      | Examples                                                                                                                                                                                                                                                                                   |
| ---------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Compat     | Runtime backports and backends            | [di-effect-foundation](../../../packages/di-effect-foundation/README.md)                                                                                                                                                                                                                   |
| Core       | Core kernel                               | [di-effect-core](../../../packages/di-effect-core/README.md)                                                                                                                                                                                                                               |
| Stdlib     | Optional utilities (no runtime semantics) | [di-effect-stdlib](../../../packages/di-effect-stdlib/README.md)                                                                                                                                                                                                                           |
| Extensions | Optional packages                         | [di-effect-observability](../../../packages/di-effect-observability/README.md), [di-effect-data](../../../packages/di-effect-data/README.md), [di-effect-orchestration](../../../packages/di-effect-orchestration/README.md), [di-effect-test](../../../packages/di-effect-test/README.md) |
| Ecosystem  | Third-party plugins                       | Industry adapters, partner tooling                                                                                                                                                                                                                                                         |

**Notes**:

- Optional capabilities are grouped as extras defined in pyproject (for example config, validation,
  performance, immutables, parallel) to keep core focused and dependency-robust.
- Stdlib provides config/serde/logging utilities; core does not depend on stdlib; stdlib may depend
  on compat and core types.
- Extension packages should reuse existing dependencies (dynaconf, structlog, prometheus,
  opentelemetry, networkx) rather than reimplementing stacks.
- Extension packages follow semantic versioning and publish compatibility ranges for core versions.
- Compatibility backports and backend selectors live in
  [`di-effect-foundation`](../../../packages/di-effect-foundation/README.md); core depends on compat
  directly ([ADR-032](adr-032-python-portability-boundary.md)).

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
- Keep app-layer minimization patterns aligned with [Enterprise Positioning][ref-5] and
  [Code Examples](../../guides/usage/code-examples.md); do not add facades or implicit scanning.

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
 CompatPkg["di-effect-foundation"]:::boundary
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
- **[ADR-032](adr-032-python-portability-boundary.md)**: Python portability boundary

---

## Appendix

### Design Prototypes - Representative Examples

#### Extension Index Sketch - Format Illustrative, Entries SSOT

```python
EXTENSIONS = {
    # Tier 2: Shared shells and core-aligned extensions
    "contracts": {
        "package": "di-effect-contracts",
        "tier": 2,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    "surface": {
        "package": "di-effect-surface",
        "tier": 2,
        "dependencies": ["core", "compat", "stdlib"],
        "min_core": "1.x",
    },
    "adapters": {
        "package": "di-effect-adapters",
        "tier": 2,
        "dependencies": ["core", "compat", "contracts"],
        "min_core": "1.x",
    },
    "data": {
        "package": "di-effect-data",
        "tier": 2,
        "dependencies": ["core", "compat", "stdlib", "adapters"],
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
        "dependencies": ["core", "compat", "stdlib", "tooling"],
        "min_core": "1.x",
    },
    "security": {
        "package": "di-effect-security",
        "tier": 2,
        "dependencies": ["core", "compat"],
        "min_core": "1.x",
    },
    # Tier 3: Integrations
    "db": {
        "package": "di-effect-adapters",
        "tier": 3,
        "dependencies": ["core", "compat", "stdlib", "adapters"],
        "min_core": "1.x",
    },
    "cloud": {
        "package": "di-effect-adapters",
        "tier": 3,
        "dependencies": ["core", "compat", "adapters"],
        "min_core": "1.x",
    },
    # Tier 4: Advanced extensions
    "distributed": {
        "package": "di-effect-data",
        "tier": 4,
        "dependencies": ["core", "compat", "stdlib", "adapters", "db", "cloud"],
        "min_core": "1.x",
    },
    "observability": {
        "package": "di-effect-observability",
        "tier": 4,
        "dependencies": ["core", "compat", "stdlib"],
        "min_core": "1.x",
    },
    "event_surfaces": {
        "package": "di-effect-contracts + di-effect-orchestration + di-effect-adapters",
        "tier": 4,
        "dependencies": ["core", "compat", "contracts"],
        "min_core": "1.x",
    },
    # Tier 5: Enterprise scenarios
    "orchestration": {
        "package": "di-effect-orchestration",
        "tier": 5,
        "dependencies": ["core", "compat", "contracts", "data", "stdlib"],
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
}
```

Notes:

- Extension index is a SSOT for supported packages and compatibility.
- If an extension exposes extras, align them to optional groups in pyproject (SSOT).
- Stdlib modules (config/serde/logging) live in `di-effect-stdlib` and are not listed in the
  extension index.
- See [Ecosystem Plan (Monorepo + Extensions)][ref-6] for the full package panorama.

#### Compatibility Matrix Sketch - Illustrative Only

```text
core 1.2.x -> obs 0.9.x, config 0.6.x
core 1.3.x -> obs 1.0.x, config 0.7.x
```

Notes:

- Publish a compatibility matrix in docs to reduce integration risk.
- Breaking hook changes require a major version bump in extensions.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | -------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 1.7     | 2026-02-01 | Clarified    | Refresh extension index dependencies (compat/stdlib alignment) | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.6     | 2026-01-29 | Amended      | Reinforce curated dependency policy and app-layer minimization | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.5     | 2026-01-26 | Amended      | Add compat tier and adapter contract constraints               | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.4     | 2026-01-26 | Amended      | Promote to Accepted; confirm extension index SSOT              | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.0     | 2026-01-22 | Accepted     | Initial ecosystem draft                                        | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[ref-1]: ../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-2]: ../../guides/usage/application-patterns.md
[ref-3]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-4]: ../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate
[ref-5]: ../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-6]: ../../planning/archive/eco-001-ecosystem-plan.md
