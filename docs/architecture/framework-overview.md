---
Status: stable
Date: 2026-05-14
subject: di-effect:architecture:framework-overview
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Framework Overview

di-effect is a dependency-injection container with an effect algebra, and a data-platform kit built
on it. This page lists the packages, maps the core runtime to its modules and shows a first example.
[DR-0040][decision-package-topology] and
[DR-0041](../decisions/dr-0041-mece-package-ontology-and-extension-modes.md) keep the reasons for
the package split.

## Package Topology

The repository holds nine packages under `packages/`. A package root holds no code, so an import
names the module that defines the name.

| Package                                                                       | Role                                                                                                    |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| [`di-effect-core`](../../packages/di-effect-core/README.md)                   | The injector, scopes, `Result`, `Effect`, `Computation`, the dependency graph, hooks and events         |
| [`di-effect-stdlib`](../../packages/di-effect-stdlib/README.md)               | Optional utilities: configuration, logging, casting, validation and parallel execution                  |
| [`di-effect-adapters`](../../packages/di-effect-adapters/README.md)           | Adapters for databases, caches, object stores and message brokers                                       |
| [`di-effect-data`](../../packages/di-effect-data/README.md)                   | The pipeline DSL, data contracts, runtime IO, and dataframe and lakehouse helpers                       |
| [`di-effect-orchestration`](../../packages/di-effect-orchestration/README.md) | Pipeline export to Airflow, Dagster, Prefect and DolphinScheduler; messaging, reactive flows and sagas  |
| [`di-effect-governance`](../../packages/di-effect-governance/README.md)       | Data catalog and lineage helpers, and the access, audit and redaction modules of its `policy` package   |
| [`di-effect-observability`](../../packages/di-effect-observability/README.md) | Logging, metrics, OpenTelemetry and resource-snapshot plugins for the core hooks                        |
| [`di-effect-cli`](../../packages/di-effect-cli/README.md)                     | The `di-effect` console script: `doctor`, `init`, `orchestration` and `resources`, and plugin discovery |
| [`di-effect-test`](../../packages/di-effect-test/README.md)                   | Pytest fixtures and law checks for code built on the core                                               |

[Architecture Layers](architecture-layers.md) gives the direction in which these packages may import
each other.

## Runtime Map

The core runtime is built from these modules of `packages/di-effect-core/src/di_effect_core`:

| Area            | Module                                                                                                                                                                              | Responsibility                                                                |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Type variables  | [`types.py`](../../packages/di-effect-core/src/di_effect_core/types.py)                                                                                                             | The shared `R`, `E`, `T` and key-bound type variables                         |
| Result          | [`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py) and [`result/outcomes.py`](../../packages/di-effect-core/src/di_effect_core/result/outcomes.py) | The success or failure value, with tracing and audit metadata                 |
| Effect          | [`runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py)                                                                                           | A function from a context to a `Result`, with its combinators                 |
| Computation     | [`computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py)                                                                                       | A function wrapper with its dependency map and marker validation              |
| Dependency keys | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py)                                                                                                     | `TypeKey`, `NameKey` and their union `DepKey`                                 |
| Registry        | [`registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py)                                                                                             | Registration, aliases, freezing and version tracking                          |
| Graph           | [`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py)                                                                                                   | The dependency graph, cycle detection, export and statistics                  |
| Compiler        | [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py)                                                                                             | `ExecutionPlan` compilation and the compatibility report                      |
| Injector        | [`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)                                                                           | Sync registration, resolution, execution, scopes, plan cache and diagnostics  |
| Threading       | [`injector/variants/threading.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py)                                                                 | The injector whose scope writes take a lock, and session sharing by token     |
| Asyncio         | [`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)                                                                     | The injector whose `resolve`, `resolve_all` and `run` are coroutines          |
| Hooks           | [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py)                                                                                                   | The pluggy hook manager for the `on_event` and `encode` hooks                 |
| Map backend     | [`runtime/maps/backend.py`](../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py)                                                                               | Selection of the persistent map implementation, and a description of the pick |

## Quick Start Guide

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.scope import Scope


class Service:
    pass


injector = Injector()
service_key = TypeKey(Service)
injector.register(service_key, lambda: Service(), scope=Scope.SINGLETON)
service = injector.resolve(service_key)
```

The [repository README](../../README.md) shows how to install the packages, and the
[usage guides](../guides/usage/README.md) hold longer examples.

## Reading Path

| Goal                                                 | Read                                                      |
| ---------------------------------------------------- | --------------------------------------------------------- |
| Understand the layers and the path of one run        | [Architecture Layers](architecture-layers.md)             |
| Understand the type contracts                        | [Type System](type-system.md)                             |
| Find the module of a subject                         | [Implementation Reference](implementation-reference.md)   |
| Understand execution, scopes, cache, and diagnostics | [Lifecycle and Diagnostics](lifecycle-and-diagnostics.md) |

[decision-package-topology]: ../decisions/dr-0040-package-topology-and-canonical-host-convergence.md
