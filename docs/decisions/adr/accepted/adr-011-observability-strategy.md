---
id: ADR-011-observability-strategy
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-22
decision_version: 2.2
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Observability Strategy
supersedes:
superseded_by:
links:
---

# ADR-011: Observability Strategy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-22
- **Decision Version**: 2.2
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines core observability hooks and logging boundaries; user
> logging policy is out of scope; it applies to
> [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Core emits events; plugins decide output and sinks.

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

Direct printing or hard-wired logging reduces testability and limits integration with enterprise
observability stacks. A pluggable mechanism is required.

---

## Problem Statement

**Core Question**: How can the framework provide structured observability without binding to a
specific logging library?

### First-Principles Requirements - Invariants

- **Output neutrality**: Core does not decide log sinks.
- **Safety**: Observability must not raise exceptions in production paths.

### Functional Requirements

- Structured events for logging, metrics, and tracing.
- Optional integration via plugins.
- Minimal overhead when disabled.
- Reuse pluggy hooks and existing observability packages when enabled.
- Define a stable core event taxonomy and payload schema.

### Assumptions

- **Optional sinks**: Users enable and configure observability sinks (structlog, prometheus, OTel)
  under the relevant scope.
- **Hook-driven**: Pluggy hooks are the primary emission mechanism.
- **Safe encoding**: Payload encoding never raises and is deterministic.

### Non-Goals

- **Full APM stack**: No storage, dashboards, or vendor-specific pipelines in core.
- **Mandatory logging**: Core does not enforce logging configuration or global handlers.
- **PII governance**: Redaction policies are handled by users or plugins.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Dependency Policy**: No mandatory logging integration; core must run without enabling any sink.
- **Return, do not print**: Core returns data objects only.
- **Safe encoding**: Safe encoder contract and adapters are SSOT in
  [ADR-026](adr-026-serialization-strategy.md).
- **Hook contracts**: Hook names and payload schema are SSOT in
  [ADR-027](adr-027-hook-contracts.md).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).

**Continued**:

- **Dependency reuse**: Use pluggy hooks; sinks reuse structlog/prometheus/opentelemetry in
  extensions or caller code; core remains sink-agnostic.
- **Exporter boundary**: SDK configuration and exporters are extension-only; core never instantiates
  sinks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Core emits hook events; logging and metrics are implemented by optional
plugins.

**Notes**:

- Core does not import metrics/tracing SDKs directly; plugins own sink integration. Structured
  logging may use structlog helpers but remains opt-in at runtime.
- Safe encoder is the default path for structured payloads
  ([ADR-026](adr-026-serialization-strategy.md)).
- Core events include registry_version, graph_version, and scope name when applicable.

### Key Object Mapping - SSOT

| Component      | Mechanism                                                                                                                                                     | Rationale                 |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------- |
| Event emission | [`di_effect_core.hooks`](../../../../packages/di-effect-core/src/di_effect_core/hooks/__init__.py)                                                            | Decouples core from sinks |
| Log payload    | [`di_effect_core.serde.safe_encode`](../../../../packages/di-effect-core/src/di_effect_core/serde/__init__.py) ([ADR-026](adr-026-serialization-strategy.md)) | Prevents logging failures |

---

## Rationale

### Direct Logging in Core

- **Strengths**: Simple for small projects.
- **Constraints**: Hard to test, hard to integrate with enterprise stacks.

### Hook-Based Observability - Selected

- **Strengths**: Pluggable and testable with zero mandatory usage/configuration.
- **Constraints**: Requires plugin setup for production telemetry.

---

## Selection Guidance

- Use core hooks for all observability events.
- Implement sinks as plugins (logging, metrics, tracing).

### Derivation Steps - From Invariants to Design

1. Output neutrality -> hooks instead of direct logging.
1. Safety invariant -> safe encoder contract.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Hooks["Hook events"]:::core
 Encoder["Safe encoder"]:::core
 Hooks --> Encoder
 end
 subgraph User["User layer"]
 direction TB
 Plugins["Obs plugins"]:::user
 Sinks["Log/metric sinks"]:::user
 end
 Hooks --> Plugins
 Plugins --> Sinks
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Core emits hook events only; plugins own all sink integrations.

---

## Impact Assessment

### Advantages

- **Flexibility**: Users choose logging and tracing stacks.
- **Testability**: Hooks can be mocked or disabled.

### Risks and Mitigations

| Risk              | Impact                 | Level  | Mitigation                         |
| ----------------- | ---------------------- | ------ | ---------------------------------- |
| No default output | Troubleshooting harder | Medium | Provide example plugins and guides |

---

## Alternatives

| Option                    | Assessment                 | Conclusion  |
| ------------------------- | -------------------------- | ----------- |
| Print in core             | Not testable in production | Not adopted |
| Mandatory logging library | Heavy dependency           | Not adopted |

---

## References

- **[ADR-015](adr-015-opentelemetry.md)**: OpenTelemetry integration
- **[ADR-026](adr-026-serialization-strategy.md)**: Serde safe encoding contract
- **[ADR-027](adr-027-hook-contracts.md)**: Hook contracts and event taxonomy
- structlog: <https://www.structlog.org/en/stable/>
- prometheus-client: <https://pypi.org/project/prometheus-client/>

---

## Appendix

### Design Prototypes - Representative Examples

#### Hook Spec Sketch - Illustrative Only

```python
from typing import Dict
from pluggy import HookspecMarker

hookspec = HookspecMarker("di_effect_core")


class ObservabilitySpec:
    @hookspec
    def on_event(self, name: str, payload: Dict[str, object]) -> None:
        """Emit a structured event; must not raise."""
```

#### Safe Encoding Example - Illustrative Only

```python
def emit_event(pm, name: str, payload: dict, encoder) -> None:
    safe_payload = {k: encoder.encode(v) for k, v in payload.items()}
    try:
        pm.hook.on_event(name=name, payload=safe_payload)
    except Exception:
        return
```

Notes:

- Safe encoding must never raise; failures should be converted to strings.
- Plugins own sink integration (structlog, prometheus, opentelemetry).

#### Structlog Plugin Sketch - Illustrative Only

```python
from typing import Any
import structlog
from di_effect_core.hooks import hookimpl

logger = structlog.get_logger("di-effect-core")


@hookimpl
def on_event(name: Any, payload: Any) -> Any:
    logger.info(name, **payload)
```

Notes:

- Plugins must not raise exceptions on logging failure.
- Use structured payloads to preserve audit and tracing metadata.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                        | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | -------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.2     | 2026-01-26 | Clarified    | Clarify sink-agnostic logging boundary | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.0     | 2026-01-22 | Accepted     | Initial hook strategy                  | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
