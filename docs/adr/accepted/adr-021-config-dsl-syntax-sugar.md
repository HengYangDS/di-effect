---
id: ADR-021-config-dsl-syntax-sugar
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-22
decision_version: 2.2
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Configuration Adapter and Syntax Sugar Specification
supersedes:
superseded_by:
links:
---

# ADR-021: Configuration Adapter and Syntax Sugar Specification

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-22
- **Decision Version**: 2.2
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Module / configuration
  layer
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the config adapter layer and syntax sugar policy for
> configuration; operator syntax sugar is governed by [ADR-022](adr-022-operator-overloading.md);
> core [`Effect`](../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py) semantics
> are unchanged.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Treat the config adapter and light syntax sugar as optional; prefer explicit code for
> core logic and external config libraries for validation.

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

Enterprises often require configuration-driven DI and policy setup. A pure DSL can weaken type
safety, while pure code can be too rigid for configuration-heavy environments.

The ecosystem already provides mature configuration and validation libraries (dynaconf,
python-dotenv, marshmallow, Pydantic 2). Reusing those reduces risk and accelerates adoption.

---

## Problem Statement

**Core Question**: Should the framework provide a configuration adapter or syntax sugar layer
without compromising type safety?

### First-Principles Requirements - Invariants

- **Core purity**: Core Effect semantics remain unchanged.
- **Type safety**: Configuration must be validated before execution.

### Functional Requirements

- Optional configuration-driven setup.
- Clear boundary between config layer and core APIs.
- Validation and mapping tools for configuration input.
- Use standard formats (TOML/JSON/.env) with existing parsers/backports, not custom parsers.
- Map configuration into typed [`di_effect_foundation.runtime.attrs.frozen`][ref-1] objects before
  execution.
- Support layered config (defaults, env overrides, secrets) without custom DSLs.

### Assumptions

- **Optional layer**: Config adapter is opt-in; core runs without it.
- **Validation first**: Config is validated before [`Injector`][ref-2] execution.
- **Typed models**: Config maps to [`di_effect_foundation.runtime.attrs.frozen`][ref-3] or validated
  models.

### Non-Goals

- **Custom DSL**: No proprietary syntax in core.
- **Runtime reload**: Live config reloads are out of scope.
- **Embedded secrets**: Secret management remains external.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

---

## Constraints

- **Core typing**: Public APIs keep explicit type hints.
- **Boundary placement**: Configuration is an extension layer, not core.
- **Compatibility**: Python 3.12-3.14; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist`
  (see [tox.ini](../../../tox.ini)).
- **Dependency reuse**: Prefer dynaconf/python-dotenv for config loading; marshmallow or Pydantic 2
  for validation (optional extras `config` and `validation`).
- **Error policy**: Config errors are framework errors ([ADR-028](adr-028-error-channel-policy.md))
  and must be safe-loggable ([ADR-011](adr-011-observability-strategy.md),
  [ADR-026](adr-026-serialization-strategy.md)).
- **Backports**: Allowed; parsing uses stdlib/backports
  ([ADR-008](adr-008-backports-integration.md)) when the relevant scope requires it.
- **Project Standard**: Use [`di_effect_foundation.runtime.attrs.frozen`][ref-4] for simple value
  objects; no dataclasses ([Guidelines: Context + Rationale (Docs Mirror)][ref-5]).

**Continued**:

- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Provide an optional config adapter layer that reuses mature libraries; no
custom DSL in core.

**Notes**:

- Config layer parses TOML/JSON/.env via stdlib/backports or optional dependencies.
- YAML parsing is out of core scope; users may supply their own parser if the relevant scope
  requires it.
- The adapter maps config to typed [`di_effect_foundation.runtime.attrs.frozen`][ref-6] models
  before [`Injector`][ref-7] execution.
- Schema validation stays outside core and is explicitly chosen by the user (marshmallow or pydantic
  v1).

---

## Rationale

### Full DSL

- **Strengths**: Config-driven workflows.
- **Constraints**: Weak type safety and harder debugging.

### Pure Code Only

- **Strengths**: Strong typing.
- **Constraints**: Less flexible for large deployments.

### Hybrid Boundary Layer - Selected

- **Strengths**: Config usability without polluting core semantics.
- **Constraints**: Requires validation and mapping utilities.

---

## Selection Guidance

- Use the config layer for deployment-time wiring.
- Keep core types and composition in code.

### Derivation Steps - From Invariants to Design

1. Core purity -> config layer outside core.
1. Type safety -> validate config before execution.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Injector["Injector"]:::core
 end
 subgraph Config["Config"]
 direction TB
 Parser["Config parser"]:::boundary
 Validator["Validator"]:::boundary
 Adapter["Config adapter"]:::boundary
 Parser --> Validator --> Adapter
 end
 Adapter --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: Config parsing and validation live outside core; only typed adapters reach
the Injector.

---

## Impact Assessment

### Advantages

- **Flexibility**: Supports enterprise configuration workflows.
- **Safety**: Validation separates config errors from runtime logic.

### Risks and Mitigations

| Risk              | Impact                | Level  | Mitigation                                              |
| ----------------- | --------------------- | ------ | ------------------------------------------------------- |
| Config-code drift | Debugging complexity  | Medium | Mapping tools and documentation                         |
| Type info loss    | Runtime errors        | Medium | Schema validation in config layer                       |
| DIY DSL creep     | Maintenance and drift | Medium | Enforce library reuse and reject custom parsers in core |

---

## Alternatives

| Option    | Assessment                         | Conclusion  |
| --------- | ---------------------------------- | ----------- |
| Full DSL  | Weak type safety                   | Not adopted |
| Code-only | Insufficient configuration support | Not adopted |

---

## References

- [ADR-002](adr-002-effect-five-layer.md): Five-layer effect architecture
- [ADR-017](adr-017-hkt-simulation.md): HKT simulation (rejected)
- [ADR-022](adr-022-operator-overloading.md): Operator overloading (syntax sugar boundary)
- [ADR-026](adr-026-serialization-strategy.md): Serde safe encoding contract
- [ADR-028](adr-028-error-channel-policy.md): Error channel policy
- dynaconf: <https://www.dynaconf.com/>
- python-dotenv: <https://pypi.org/project/python-dotenv/>

**Continued**:

- marshmallow: <https://marshmallow.readthedocs.io/en/latest/>
- Pydantic: <https://pypi.org/project/pydantic/>

---

## Appendix

### Design Prototypes - Representative Examples

#### Config Adapter Sketch - Illustrative Only

```python
from typing import Any, Dict
from di_effect_foundation.runtime.attrs import frozen

from di_effect_core.exceptions.configuration.config import ConfigError


@frozen(slots=True)
class DatabaseConfig:
    dsn: str
    pool_size: int = 5


def load_config(data: Dict[str, Any]) -> DatabaseConfig:
    if "dsn" not in data:
        raise ConfigError("Missing dsn", code="CFG001")
    return DatabaseConfig(dsn=data["dsn"], pool_size=int(data.get("pool_size", 5)))
```

#### Dynaconf Integration Sketch - Illustrative Only

```python
from typing import Any
from dynaconf import Dynaconf
from di_effect_core.exceptions.configuration.config import ConfigError


class DatabaseConfig:
    def __init__(self, dsn: str, pool_size: int) -> None:
        self.dsn = dsn
        self.pool_size = pool_size


def load_config(data: Any) -> DatabaseConfig:
    if not isinstance(data, dict) or "dsn" not in data:
        raise ConfigError("Missing dsn", code="CFG001")
    return DatabaseConfig(dsn=str(data["dsn"]), pool_size=int(data.get("pool_size", 5)))


def load_settings() -> DatabaseConfig:
    settings = Dynaconf(settings_files=["settings.toml", ".secrets.toml"])
    return load_config(settings.as_dict().get("database", {}))
```

Notes:

- Config validation happens before Injector execution.
- Config errors use framework exceptions ([ADR-007](adr-007-exceptions-implementation.md)).

#### Layered Config Pipeline Sketch - Illustrative Only

```python
from typing import Dict, Any

from di_effect_foundation.packaging.toml import tomllib


def load_toml(path: str) -> Dict[str, Any]:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def load_env(path: str) -> Dict[str, Any]:
    env: Dict[str, Any] = {}
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            env[key.strip()] = value.strip()
    return env


def merge(*configs: Dict[str, Any]) -> Dict[str, Any]:
    merged: Dict[str, Any] = {}
    for config in configs:
        merged.update(config)
    return merged


def load_pipeline() -> Any:
    base = load_toml("settings.toml")
    env = load_env(".env")
    secrets = load_toml(".secrets.toml")
    return merge(base, env, secrets)
```

Notes:

- Use dynaconf/python-dotenv for layered config; no bespoke parser.
- Keep merge order explicit (base < env < secrets).

#### Pydantic 2 Adapter Sketch - Illustrative Only

```python
from pydantic import BaseModel


class ApiConfig(BaseModel):
    timeout_ms: int
    retries: int = 3
```

Notes:

- Pydantic 2 is the validated option for Python 3.12+ runtime validation.
- Pydantic 2 is optional and stays outside core; map to
  [`di_effect_foundation.runtime.attrs.frozen`][ref-8] if the relevant scope requires it.
- Keep Pydantic out of core unless a governed adapter profile selects it explicitly.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-22 | Accepted     | Initial hybrid approach                         | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[ref-1]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-2]: ../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
[ref-3]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-4]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-5]: ../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate
[ref-6]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-7]: ../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
[ref-8]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
