---
Status: stable
Date: 2026-05-14
---

# Implementation Reference

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [Architecture](README.md)

This file is a map to concrete modules. It is intentionally not an API manual, copied source
listing, or phase implementation plan.

## Authority Trace

This implementation map is derived from package source trees, package READMEs, and the tracked
Python portability authority policy, especially
[`di-effect-core`](../../packages/di-effect-core/README.md),
[`di-effect-compat`](../../packages/di-effect-compat/README.md), and
[`.config/tooling/repo/python_portability_authority.toml`][ref-1]. It points to owners; it does not
define public API by itself.

## Core Runtime Modules

| Subject                      | Source                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Shared types                 | [`packages/di-effect-core/src/di_effect_core/types.py`](../../packages/di-effect-core/src/di_effect_core/types.py)                                                                                                                                                                                                                                                                                                                   |
| Result channel               | [`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py), [`result/outcomes.py`](../../packages/di-effect-core/src/di_effect_core/result/outcomes.py), [`result/combinators.py`](../../packages/di-effect-core/src/di_effect_core/result/combinators.py), [`result/safe.py`](../../packages/di-effect-core/src/di_effect_core/result/safe.py)                                                             |
| Effect runtime               | [`runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py), [`runtime/cache.py`](../../packages/di-effect-core/src/di_effect_core/runtime/cache.py), [`runtime/lazy.py`](../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py), [`runtime/resilience.py`](../../packages/di-effect-core/src/di_effect_core/runtime/resilience.py)                                                         |
| Computation and markers      | [`computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py), [`computation/marker_contracts.py`](../../packages/di-effect-core/src/di_effect_core/computation/marker_contracts.py), [`markers/`](../../packages/di-effect-core/src/di_effect_core/markers)                                                                                                                                         |
| Dependency identity          | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py), [`keys/normalize.py`](../../packages/di-effect-core/src/di_effect_core/keys/normalize.py), [`keys/identity.py`](../../packages/di-effect-core/src/di_effect_core/keys/identity.py), [`keys/description.py`](../../packages/di-effect-core/src/di_effect_core/keys/description.py)                                                                   |
| Registry                     | [`registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py), [`registry/registration.py`](../../packages/di-effect-core/src/di_effect_core/registry/registration.py), [`registry/scope.py`](../../packages/di-effect-core/src/di_effect_core/registry/scope.py), [`registry/builder.py`](../../packages/di-effect-core/src/di_effect_core/registry/builder.py)                                           |
| Graph                        | [`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py), [`graph/edge.py`](../../packages/di-effect-core/src/di_effect_core/graph/edge.py), [`graph/kernel/`](../../packages/di-effect-core/src/di_effect_core/graph/kernel), [`graph/lineage.py`](../../packages/di-effect-core/src/di_effect_core/graph/lineage.py), [`graph/stats.py`](../../packages/di-effect-core/src/di_effect_core/graph/stats.py) |
| Compiler and plans           | [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py), [`compiler/spec_plan.py`](../../packages/di-effect-core/src/di_effect_core/compiler/spec_plan.py), [`injector/plan_ops/`](../../packages/di-effect-core/src/di_effect_core/injector/plan_ops), [`injector/plan_cache/`](../../packages/di-effect-core/src/di_effect_core/injector/plan_cache)                                               |
| Injector variants            | [`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py), [`injector/variants/threading.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py), [`injector/variants/asyncio.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)                                                                                      |
| Resolution services          | [`injector/resolve_ops/`](../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops), [`injector/services/sync/`](../../packages/di-effect-core/src/di_effect_core/injector/services/sync), [`injector/services/asyncio/`](../../packages/di-effect-core/src/di_effect_core/injector/services/asyncio), [`injector/resolution.py`](../../packages/di-effect-core/src/di_effect_core/injector/resolution.py)              |
| Scopes                       | [`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py), [`scope/context.py`](../../packages/di-effect-core/src/di_effect_core/scope/context.py), [`scope/runtime/`](../../packages/di-effect-core/src/di_effect_core/scope/runtime), [`injector/scopes.py`](../../packages/di-effect-core/src/di_effect_core/injector/scopes.py)                                                                    |
| Events and hooks             | [`events/`](../../packages/di-effect-core/src/di_effect_core/events), [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py), [`hooks/plugins.py`](../../packages/di-effect-core/src/di_effect_core/hooks/plugins.py)                                                                                                                                                                                     |
| Diagnostics and exceptions   | [`diagnostics/`](../../packages/di-effect-core/src/di_effect_core/diagnostics), [`exceptions/`](../../packages/di-effect-core/src/di_effect_core/exceptions)                                                                                                                                                                                                                                                                         |
| Policy                       | [`policy/`](../../packages/di-effect-core/src/di_effect_core/policy)                                                                                                                                                                                                                                                                                                                                                                 |
| Optional dependency registry | [`optional/`](../../packages/di-effect-core/src/di_effect_core/optional)                                                                                                                                                                                                                                                                                                                                                             |
| Serialization                | [`serde/`](../../packages/di-effect-core/src/di_effect_core/serde)                                                                                                                                                                                                                                                                                                                                                                   |

## Compatibility Boundary

[`di-effect-compat`](../../packages/di-effect-compat/README.md) owns Python-version, optional-SDK,
dynamic-typing, stdlib, packaging, and persistent-map compatibility. The approved modules are
governed by [`.config/tooling/repo/python_portability_authority.toml`][ref-1] and mirrored in the
package README.

Do not add compatibility helpers in core, tooling, or architecture docs to preserve old caller
names.

## Support And Extension Packages

| Package       | Primary source of truth                                                                                                                                                                                  |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Contracts     | [`packages/di-effect-contracts/README.md`](../../packages/di-effect-contracts/README.md) and [`src/di_effect_contracts`](../../packages/di-effect-contracts/src/di_effect_contracts)                     |
| Observability | [`packages/di-effect-observability/README.md`](../../packages/di-effect-observability/README.md) and [`src/di_effect_observability`](../../packages/di-effect-observability/src/di_effect_observability) |
| Adapters      | [`packages/di-effect-adapters/README.md`](../../packages/di-effect-adapters/README.md) and [`src/di_effect_adapters`](../../packages/di-effect-adapters/src/di_effect_adapters)                          |
| Data          | [`packages/di-effect-data/README.md`](../../packages/di-effect-data/README.md) and [`src/di_effect_data`](../../packages/di-effect-data/src/di_effect_data)                                              |
| Orchestration | [`packages/di-effect-orchestration/README.md`](../../packages/di-effect-orchestration/README.md) and [`src/di_effect_orchestration`](../../packages/di-effect-orchestration/src/di_effect_orchestration) |
| Governance    | [`packages/di-effect-governance/README.md`](../../packages/di-effect-governance/README.md) and [`src/di_effect_governance`](../../packages/di-effect-governance/src/di_effect_governance)                |
| Security      | [`packages/di-effect-security/README.md`](../../packages/di-effect-security/README.md) and [`src/di_effect_security`](../../packages/di-effect-security/src/di_effect_security)                          |
| Stdlib        | [`packages/di-effect-stdlib/README.md`](../../packages/di-effect-stdlib/README.md) and [`src/di_effect_stdlib`](../../packages/di-effect-stdlib/src/di_effect_stdlib)                                    |
| Surface       | [`packages/di-effect-surface/README.md`](../../packages/di-effect-surface/README.md) and [`src/di_effect_surface`](../../packages/di-effect-surface/src/di_effect_surface)                               |
| AI            | [`packages/di-effect-ai/README.md`](../../packages/di-effect-ai/README.md) and [`src/di_effect_ai`](../../packages/di-effect-ai/src/di_effect_ai)                                                        |
| Test          | [`packages/di-effect-test/README.md`](../../packages/di-effect-test/README.md) and [`src/di_effect_test`](../../packages/di-effect-test/src/di_effect_test)                                              |
| CLI           | [`packages/di-effect-cli/README.md`](../../packages/di-effect-cli/README.md) and [`src/di_effect_cli`](../../packages/di-effect-cli/src/di_effect_cli)                                                   |
| Tooling       | [`packages/di-effect-tooling/README.md`](../../packages/di-effect-tooling/README.md) and [`src/di_effect_tooling`](../../packages/di-effect-tooling/src/di_effect_tooling)                               |

## Import Examples

Use concrete modules:

```python
from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.keys.core import NameKey, TypeKey
from di_effect_compat.runtime.map_backend import map_backend
```

Avoid package-root imports and alias imports. If a caller needs a new public surface, add the
canonical module or package README evidence first; do not paper over it in architecture prose.

[ref-1]: ../../.config/tooling/repo/python_portability_authority.toml
