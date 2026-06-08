---
id: ADR-015-opentelemetry
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.3
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Optional OpenTelemetry Integration
supersedes:
superseded_by:
links:
---

# ADR-015: Optional OpenTelemetry Integration

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.3
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-observability](../../../../packages/di-effect-observability/README.md) /
  Module / observability extensions
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines optional OpenTelemetry integration as an extension
> plugin; API/SDK dependencies are not core and remain opt-in.
>
> **Ops Note**: Integration is enabled via plugins; exporters are configured by the application.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Enable OpenTelemetry via the plugin; core remains no-op when the plugin is not
> registered.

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
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

Enterprise environments often standardize on OpenTelemetry. Mandatory instrumentation would increase
footprint and operational coupling, so integration must be opt-in.

---

## Problem Statement

**Core Question**: How can the framework support OpenTelemetry without imposing mandatory usage or
configuration?

### First-Principles Requirements - Invariants

- **Zero mandatory overhead**: Core must run without OpenTelemetry configured or enabled.
- **Pluggability**: Observability hooks enable integrations without core changes.

### Functional Requirements

- Optional plugin-based tracing.
- Clear activation mechanism.
- Stable hook contracts.
- Context propagation across async boundaries using Python 3.12 stdlib `contextvars`.
- Stable span naming and attribute conventions.

### Assumptions

- **Core dependencies**: OpenTelemetry API/SDK are extension dependencies; exporters are optional
  and app-managed.
- **Exporter config**: Exporters are configured by the application, not core.
- **Contextvars**: Async context propagation relies on Python 3.12 stdlib `contextvars`.

### Non-Goals

- **Exporter bundles**: No default exporters or collectors shipped with core.
- **User instrumentation**: Core does not instrument user code beyond DI events.
- **Implicit enablement**: Tracing is never enabled by default.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Dependency Policy**: OpenTelemetry API/SDK are extension dependencies; core has no tracing
  dependencies.
- **Exporter boundary**: Exporters and vendor SDKs are never core dependencies; they live in
  extensions or application code.
- **Hook mechanism**: Observability uses hook interfaces
  ([ADR-011](adr-011-observability-strategy.md), [ADR-027](adr-027-hook-contracts.md)).
- **Extension index**: Official extensions are listed in
  [ADR-020](adr-020-enterprise-architecture.md).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).

**Continued**:

- **Dependency reuse**: Use opentelemetry-api/sdk from
  [`pyproject.toml`](../../../../pyproject.toml); avoid custom tracing stacks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Provide OpenTelemetry integration as a plugin enabled via registration.

**Notes**:

- The plugin uses OpenTelemetry API/SDK directly; if tracing is not configured, it behaves as a
  no-op.
- Span naming and attributes are standardized to keep dashboards comparable across services.

---

## Rationale

### Always-On OpenTelemetry

- **Strengths**: Turnkey tracing and uniform defaults.
- **Constraints**: Forces config decisions into core and increases operational coupling.

### Optional Plugin - Selected

- **Strengths**: Zero cost when disabled; compatible with enterprise stacks.
- **Constraints**: Requires explicit configuration.

---

## Selection Guidance

- Enable the OpenTelemetry plugin only when tracing is required.
- Keep core observability hooks stable and versioned.

### Derivation Steps - From Invariants to Design

1. Zero mandatory overhead -> plugin via registration.
1. Pluggability -> hook-based integration.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Hooks["Obs hooks"]:::core
 end
 subgraph Plugin["Plugin"]
 direction TB
 OTel["OTel plugin"]:::boundary
 SDK["OTel API/SDK"]:::boundary
 OTel --> SDK
 end
 Hooks --> OTel
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: Core emits hooks only; OpenTelemetry lives entirely in optional plugins.

---

## Impact Assessment

### Advantages

- **Dependency-robust core**: No mandatory OpenTelemetry configuration.
- **Enterprise ready**: Works with standard tracing stacks.

### Risks and Mitigations

| Risk                   | Impact         | Level  | Mitigation                       |
| ---------------------- | -------------- | ------ | -------------------------------- |
| Integration complexity | Setup friction | Medium | Provide example plugins and docs |

---

## Compatibility Strategy

- OpenTelemetry API/SDK are extension dependencies; exporters and configuration remain
  application-owned.
- Keep hook interfaces backward compatible.

---

## Alternatives

| Option                | Assessment                 | Conclusion  |
| --------------------- | -------------------------- | ----------- |
| Always-on integration | Removes opt-in boundary    | Not adopted |
| No integration        | Enterprise tracing blocked | Not adopted |

---

## References

- **[ADR-011](adr-011-observability-strategy.md)**: Observability strategy
- **[ADR-020](adr-020-enterprise-architecture.md)**: Enterprise architecture and ecosystem layout
- **[ADR-027](adr-027-hook-contracts.md)**: Hook contracts and event taxonomy
- OpenTelemetry: <https://opentelemetry.io/>

---

## Appendix

### Design Prototypes - Representative Examples

#### Plugin Sketch - Illustrative Only

```python
from typing import Any
from pluggy import HookimplMarker

hookimpl = HookimplMarker("di_effect_core")

from opentelemetry import trace


class OpenTelemetryPlugin:
    @hookimpl
    def on_event(self, name: Any, payload: Any) -> Any:
        tracer = trace.get_tracer("di-effect-core")
        with tracer.start_as_current_span(name) as span:
            span.set_attribute("di.event.name", str(name))
            span.set_attribute("di.event.payload", repr(payload))
```

Notes:

- Plugin is optional; if tracing is not configured, it becomes a no-op.
- Core runtime path does not import OpenTelemetry; only the plugin module does.
- Plugin import path:
  [`di_effect_observability.plugins.opentelemetry`][implementation-opentelemetry-implementation].

#### Span Naming and Attributes - Illustrative Only

```python
SPAN_NAME = "di_effect_core.resolve"
ATTRS = {
    "di.registry_version": 42,
    "di.scope": "request",
    "di.dependency": "pkg.Service",
}
```

Notes:

- Use stable names to keep dashboards consistent across deployments.
- Attributes should avoid sensitive data and remain low-cardinality.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                       | Impact                                                        | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------------- | ------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 2.3     | 2026-01-26 | Amended      | Move OTel API/SDK to extensions; keep core hooks only | Changes active ruling while preserving the decision identity. | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 2.2     | 2026-01-26 | Clarified    | Clarify exporter boundary                             | Narrows interpretation without expanding decision authority.  | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.0     | 2026-01-21 | Amended      | Plugin-based integration proposed                     | Changes active ruling while preserving the decision identity. | [Decision](#decision) + [Rationale](#rationale)                         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-opentelemetry-implementation]: ../../../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
