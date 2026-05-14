# Framework Overview

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [Core Documents Index](README.md)

This is the current architecture entry point for the DI + Effect framework. It explains how to read
the design surface, where implementation truth lives, and which documents to use for deeper work.
Generated evidence blocks are retained only because docs governance owns them; they are audit
artifacts, not architecture narrative.

## Authority Order

Use the narrowest canonical surface that answers the question:

1. [Tao Source Text](../../system/tao.md) for judgment, boundary, compression, and evidence
   interpretation.
1. [OpenSpec specs](../../openspec/specs/README.md) and
   [OpenSpec change guidance](../../openspec/changes/README.md) for live behavior and change
   lifecycle.
1. [ADR Index](../adr/adr-index.md) for durable architecture decisions.
1. [DEC Index](../dec/README.md) for durable tooling and collaboration decisions.
1. Package sources and package READMEs for implemented module truth.
1. This architecture directory for derived explanation, navigation, and implementation context.

The repository has one kernel:

```text
tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve
```

The self-hosting repository system and the `di-effect` capability system share that kernel. They do
not define separate truth centers.

## Current Shape

Core runtime code lives in [`packages/di-effect-core`](../../packages/di-effect-core/README.md).
Compatibility code lives in
[`packages/di-effect-compat`](../../packages/di-effect-compat/README.md). Observability plugins live
in [`packages/di-effect-observability`](../../packages/di-effect-observability/README.md). Other
packages provide adapters, governance, orchestration, security, surface, test, and tooling
capabilities under [`packages/`](../../packages/).

Package roots are declaration-only. Import examples in architecture docs must name explicit
submodules rather than relying on package-root facades:

```python
from di_effect_core.keys.core import DepKey
from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.hooks.core import HookManager
```

Do not introduce new package-root exports, forwarding shells, or caller-preservation aliases when
updating architecture material. The approved compatibility boundary is
[`packages/di-effect-compat`](../../packages/di-effect-compat/README.md).

## Runtime Map

The core runtime is organized around small concrete modules:

| Area                 | Canonical location                                                                                                                                | Responsibility                                      |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| Dependency keys      | [`di_effect_core/keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py)                                                    | Type and name keys for registry addressing          |
| Registry             | [`di_effect_core/registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py)                                            | Dependency registrations, aliases, version tracking |
| Injector variants    | [`di_effect_core/injector/variants/`](../../packages/di-effect-core/src/di_effect_core/injector/variants/)                                        | Sync, thread-safe, and asyncio injector surfaces    |
| Compiler             | [`di_effect_core/compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py)                                            | Execution plan construction                         |
| Dependency graph     | [`di_effect_core/graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py)                                                  | Graph structure and cycle-aware traversal           |
| Hooks                | [`di_effect_core/hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py)                                                  | Pluggy-based extension hooks                        |
| Map backend          | [`di_effect_compat/runtime/map_backend.py`](../../packages/di-effect-compat/src/di_effect_compat/runtime/map_backend.py)                          | Persistent map compatibility and selection          |
| OpenTelemetry plugin | [`di_effect_observability/plugins/opentelemetry.py`](../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py) | Observability adapter plugin                        |

High-level dependency sketch:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  compat["di-effect-compat"] --> keys["keys"]
  keys --> registry["registry"]
  registry --> injector["injector variants"]
  graph["graph"] --> injector
  compiler["compiler"] --> injector
  hooks["hooks"] --> injector
  result["result"] --> injector
  observability["di-effect-observability"] --> hooks
```

## Reading Path

Large architecture documents are split into parent entry files plus same-named section directories.
Use the parent file first, then follow its section links.

| Goal                           | Start here                                                                           |
| ------------------------------ | ------------------------------------------------------------------------------------ |
| Build a mental model           | [Foundations and concepts](framework-overview-foundations-and-concepts.md)           |
| Use the framework API          | [Quick start and API reference](framework-overview-quick-start-and-api-reference.md) |
| See examples and FAQ           | [Quick start examples](framework-overview-quick-start-and-examples.md)               |
| Understand layers and dataflow | [Architecture Layers](architecture-layers.md)                                        |
| Understand type contracts      | [Type System](type-system.md)                                                        |
| Inspect concrete modules       | [Implementation Reference](implementation-reference.md)                              |
| Review lifecycle diagnostics   | [Lifecycle, Compilation, and Diagnostics](lifecycle-and-diagnostics.md)              |
| Read historical delivery plan  | [Implementation Roadmap and Optimization](implementation-roadmap.md)                 |

## Validation

Use repository command-plane entries, not root helper scripts:

```sh
./di-effect docs check fast docs/architecture
./di-effect repo check governance agent-directives
```

For generated status, freshness, release, and planning evidence, use the command output and the
canonical planning or release docs. Do not copy transient metrics into this overview.

## Generated Evidence Appendix

The following blocks are machine-managed by docs governance. They keep DocOS artifacts current, but
they do not override the authority order above.

### Status Metrics

<!-- DOC-AUTO: status_metrics -->

- Test collection: collection summary unavailable
- Test scope: scope unavailable

<!-- /DOC-AUTO -->

### Documentation Freshness Audit

<!-- DOC-AUTO: doc_freshness_audit -->

- Governed docs: 519
- Stale (age): 0
- Missing metadata: 58

| Path                                                                                              | Class | Last Updated | Age (days) | Issue            |
| ------------------------------------------------------------------------------------------------- | ----- | ------------ | ---------- | ---------------- |
| docs/adr/accepted/adr-001-immutability.md                                                         | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-002-effect-five-layer.md                                                    | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-003-effect-standardization.md                                               | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-004-di-run-return.md                                                        | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-005-scope-abstraction.md                                                    | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-006-constructor-injection.md                                                | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-007-exceptions-implementation.md                                            | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-008-backports-integration.md                                                | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-009-type-variable-management.md                                             | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-010-async-processing.md                                                     | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-011-observability-strategy.md                                               | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-012-thread-safety.md                                                        | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-013-progressive-compilation.md                                              | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-014-parallel-resolution.md                                                  | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-015-opentelemetry.md                                                        | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-016-global-cache.md                                                         | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-017-hkt-simulation.md                                                       | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-018-graph-persistence.md                                                    | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-020-enterprise-architecture.md                                              | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-021-config-dsl-syntax-sugar.md                                              | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-022-operator-overloading.md                                                 | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-023-result-type-definition.md                                               | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-024-result-extensions.md                                                    | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-025-optional-dependencies.md                                                | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-026-serialization-strategy.md                                               | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-027-hook-contracts.md                                                       | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-028-error-channel-policy.md                                                 | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-029-mapbackend-strategy.md                                                  | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-030-dependency-key-policy.md                                                | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-031-field-capability-absorption.md                                          | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-032-python-portability-boundary.md                                          | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-033-dependency-cycle-policy.md                                              | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-034-pipeline-dsl-specification.md                                           | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-035-orchestration-adapter-contract.md                                       | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-036-resource-limits-placement.md                                            | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-037-ir-foundation-and-audit-envelope.md                                     | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md                           | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md                      | core  | missing      |            | missing metadata |
| docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md                            | core  | missing      |            | missing metadata |
| docs/adr/archive/adr-019-visualization.md                                                         | core  | missing      |            | missing metadata |
| docs/adr/templates/adr-template.md                                                                | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-001-open-spec-governance.md                                                 | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-003-architecture-tooling-likec4.md                                          | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-004-architecture-checks-python.md                                           | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-008-openspec-only-sdd-toolchain.md                                          | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md             | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md          | core  | missing      |            | missing metadata |
| docs/dec/accepted/dec-011-single-command-plane-and-directive-driven-convergence.md                | core  | missing      |            | missing metadata |
| docs/dec/archive/dec-002-architecture-tooling-structurizr.md                                      | core  | missing      |            | missing metadata |

<!-- /DOC-AUTO -->

### Package Inventory

<!-- DOC-AUTO: package_inventory -->

| Package                   | Location                                                                               |
| ------------------------- | -------------------------------------------------------------------------------------- |
| `di-effect-adapters`      | [`packages/di-effect-adapters`](../../packages/di-effect-adapters/README.md)           |
| `di-effect-ai`            | [`packages/di-effect-ai`](../../packages/di-effect-ai/README.md)                       |
| `di-effect-cli`           | [`packages/di-effect-cli`](../../packages/di-effect-cli/README.md)                     |
| `di-effect-compat`        | [`packages/di-effect-compat`](../../packages/di-effect-compat/README.md)               |
| `di-effect-contracts`     | [`packages/di-effect-contracts`](../../packages/di-effect-contracts/README.md)         |
| `di-effect-core`          | [`packages/di-effect-core`](../../packages/di-effect-core/README.md)                   |
| `di-effect-data`          | [`packages/di-effect-data`](../../packages/di-effect-data/README.md)                   |
| `di-effect-governance`    | [`packages/di-effect-governance`](../../packages/di-effect-governance/README.md)       |
| `di-effect-observability` | [`packages/di-effect-observability`](../../packages/di-effect-observability/README.md) |
| `di-effect-orchestration` | [`packages/di-effect-orchestration`](../../packages/di-effect-orchestration/README.md) |
| `di-effect-security`      | [`packages/di-effect-security`](../../packages/di-effect-security/README.md)           |
| `di-effect-stdlib`        | [`packages/di-effect-stdlib`](../../packages/di-effect-stdlib/README.md)               |
| `di-effect-surface`       | [`packages/di-effect-surface`](../../packages/di-effect-surface/README.md)             |
| `di-effect-test`          | [`packages/di-effect-test`](../../packages/di-effect-test/README.md)                   |
| `di-effect-tooling`       | [`packages/di-effect-tooling`](../../packages/di-effect-tooling/README.md)             |

<!-- /DOC-AUTO -->

### Core Module Tree

<!-- DOC-AUTO: core_module_tree -->

<!-- /DOC-AUTO -->

### Test Layout Tree

<!-- DOC-AUTO: test_layout_tree -->

<!-- /DOC-AUTO -->

## Section Index

This entry point keeps stable anchors and links to focused section files.

- [Minimal Onboarding Path (Week
  1)](framework-overview-foundations-and-concepts.md#minimal-onboarding-path-week-1)
- [Why This Framework][ref-1]
- [Core Concepts](framework-overview-foundations-and-concepts.md#core-concepts)
- [Quick Start](framework-overview-quick-start-and-api-reference.md#quick-start)
- [ADR Decision Summary][ref-2]
- [API Reference](framework-overview-quick-start-and-api-reference.md#api-reference)
- [Quick Start Guide](framework-overview-quick-start-and-examples.md#quick-start-guide)
- [Examples and FAQ](framework-overview-quick-start-and-examples.md#examples-and-faq)
- [Examples and FAQ
  Appendix](framework-overview-quick-start-and-examples.md#examples-and-faq-appendix)

## Minimal Onboarding Path (Week 1)

Complete section:
[Minimal Onboarding Path (Week
1)](framework-overview-foundations-and-concepts.md#minimal-onboarding-path-week-1).

## Why This Framework

Complete section:
[Why This Framework](framework-overview-foundations-and-concepts.md#why-this-framework).

## Core Concepts

Complete section: [Core Concepts](framework-overview-foundations-and-concepts.md#core-concepts).

## Quick Start

Complete section: [Quick Start](framework-overview-quick-start-and-api-reference.md#quick-start).

## ADR Decision Summary

Complete section: [ADR Decision Summary][ref-3].

## API Reference

Complete section:
[API Reference](framework-overview-quick-start-and-api-reference.md#api-reference).

## Quick Start Guide

Complete section:
[Quick Start Guide](framework-overview-quick-start-and-examples.md#quick-start-guide).

## Examples and FAQ

Complete section:
[Examples and FAQ](framework-overview-quick-start-and-examples.md#examples-and-faq).

## Examples and FAQ Appendix

Complete section:
[Examples and FAQ
Appendix](framework-overview-quick-start-and-examples.md#examples-and-faq-appendix).

[ref-1]: framework-overview-foundations-and-concepts.md#why-this-framework
[ref-2]: framework-overview-quick-start-and-api-reference.md#adr-decision-summary
[ref-3]: framework-overview-quick-start-and-api-reference.md#adr-decision-summary
