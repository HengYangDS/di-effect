---
Status: stable
Date: 2026-05-14
---

# Framework Overview

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [Architecture](README.md)

This document is the first architecture reading surface for the DI + Effect repository. It
compresses the current package topology and runtime map without replacing Tao, OpenSpec, ADRs, DECs,
or package sources.

## Architecture Kernel

The repository has one conceptual kernel:

```text
tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve
```

The chain reads as one operating sequence: Tao gives judgment vocabulary; a subject scopes the thing
being changed; contracts bind what must hold; IR carries the executable shape; transitions record
state movement; inscriptions write evidence; the chronicle keeps durable memory; evolution feeds the
next change.

The runtime package family and the self-hosting repository tooling are projections over that kernel.
They do not create separate truth centers. For behavior changes, start with OpenSpec; for durable
architecture boundaries, start with ADRs; for command-plane or collaboration rules, start with DECs.

## Authority Trace

This overview is derived from [`system/tao.md`](../../system/tao.md),
[ADR-040](../adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md),
[ADR-041](../adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md), package READMEs,
and the current package source tree. It compresses those surfaces; it does not replace them.

## Package Topology

Package roots are intentionally thin. Import examples must name explicit submodules; package roots
do not export public API.

| Package                                                                       | Role                                                                                                      |
| ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| [`di-effect-core`](../../packages/di-effect-core/README.md)                   | Core runtime, computation algebra, dependency injection, graph, hooks, diagnostics, and policy primitives |
| [`di-effect-compat`](../../packages/di-effect-compat/README.md)               | Python portability and persistent-map compatibility boundary                                              |
| [`di-effect-contracts`](../../packages/di-effect-contracts/README.md)         | Provider-neutral declarations and repository transition contracts                                         |
| [`di-effect-adapters`](../../packages/di-effect-adapters/README.md)           | Provider-specific adapter substrate for database, storage, cache, and messaging bindings                  |
| [`di-effect-data`](../../packages/di-effect-data/README.md)                   | Pipeline DSL, data contracts, runtime IO, artifacts, CDC, and data quality families                       |
| [`di-effect-orchestration`](../../packages/di-effect-orchestration/README.md) | Orchestration compilation, provider projections, workers, streams, and coordination patterns              |
| [`di-effect-observability`](../../packages/di-effect-observability/README.md) | Logging, metrics, OpenTelemetry, and observability plugin extensions                                      |
| [`di-effect-governance`](../../packages/di-effect-governance/README.md)       | Catalog, access policy, audit, lineage view, and governance helpers                                       |
| [`di-effect-security`](../../packages/di-effect-security/README.md)           | Security controls and crypto integrations                                                                 |
| [`di-effect-stdlib`](../../packages/di-effect-stdlib/README.md)               | Optional utilities outside the core runtime boundary                                                      |
| [`di-effect-surface`](../../packages/di-effect-surface/README.md)             | Shared invocation contexts and transport helpers                                                          |
| [`di-effect-ai`](../../packages/di-effect-ai/README.md)                       | AI adapter, provider, prompt, MCP, and tooling-registry helpers                                           |
| [`di-effect-test`](../../packages/di-effect-test/README.md)                   | Testing utilities, fixtures, and law checks                                                               |
| [`di-effect-cli`](../../packages/di-effect-cli/README.md)                     | Local human and agent command surface for the repository system                                           |
| [`di-effect-tooling`](../../packages/di-effect-tooling/README.md)             | Repository automation, DocsOps, MCP runtime and servers, packaging, checks, and quality operations        |

The compatibility package is the only approved portability surface. Do not add alternate
compatibility modules, package-root forwarding shells, or caller-preservation aliases. Exact py36+
compatibility authority lives in [`.config/tooling/repo/py36_compat.toml`][ref-1].

## Runtime Map

The core runtime is built from concrete modules with narrow responsibilities:

| Area            | Canonical module                                                                                                                                                                                   | Responsibility                                                                |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Type variables  | [`di_effect_core/types.py`](../../packages/di-effect-core/src/di_effect_core/types.py)                                                                                                             | Shared `R`, `E`, `T`, and key-bound type variables                            |
| Result          | [`di_effect_core/result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py) and [`result/outcomes.py`](../../packages/di-effect-core/src/di_effect_core/result/outcomes.py) | Success/failure value channel with tracing and audit metadata                 |
| Effect          | [`di_effect_core/runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py)                                                                                           | Pure Reader + Result composition                                              |
| Computation     | [`di_effect_core/computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py)                                                                                       | Function wrapper with dependency metadata and marker validation               |
| Dependency keys | [`di_effect_core/keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py)                                                                                                     | `TypeKey`, `NameKey`, and dependency-key identity                             |
| Registry        | [`di_effect_core/registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py)                                                                                             | Registration, aliases, freezing, and version tracking                         |
| Graph           | [`di_effect_core/graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py)                                                                                                   | Dependency graph, cycle checks, export, and statistics                        |
| Compiler        | [`di_effect_core/compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py)                                                                                             | `ExecutionPlan` compilation and compatibility reporting                       |
| Injector        | [`di_effect_core/injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)                                                                           | Sync registration, resolution, execution, scopes, plan cache, and diagnostics |
| Threading       | [`di_effect_core/injector/variants/threading.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py)                                                                 | Thread-safe injector scope writes and shared session binding                  |
| Asyncio         | [`di_effect_core/injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)                                                                     | Async registration, resolution, execution, and scopes                         |
| Hooks           | [`di_effect_core/hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py)                                                                                                   | Pluggy-backed event and encoding hook manager                                 |
| Map backend     | [`di_effect_compat/runtime/map_backend.py`](../../packages/di-effect-compat/src/di_effect_compat/runtime/map_backend.py)                                                                           | Persistent map selection and diagnostics                                      |

## Quick Start Guide

Use explicit submodule imports:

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

This example is intentionally small. For behavior details, read the canonical module source and the
package README before expanding architecture examples.

## Reading Path

| Goal                                                 | Read                                                      |
| ---------------------------------------------------- | --------------------------------------------------------- |
| Understand authority and package topology            | This document                                             |
| Understand runtime layers and data flow              | [Architecture Layers](architecture-layers.md)             |
| Understand type contracts                            | [Type System](type-system.md)                             |
| Find concrete modules                                | [Implementation Reference](implementation-reference.md)   |
| Understand execution, scopes, cache, and diagnostics | [Lifecycle and Diagnostics](lifecycle-and-diagnostics.md) |
| Understand where planning belongs                    | [Planning Boundary](planning-boundary.md)                 |

## Validation

```sh
./di-effect docs check fast docs/architecture
./di-effect repo check governance agent-directives
```

[ref-1]: ../../.config/tooling/repo/py36_compat.toml
