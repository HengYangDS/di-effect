---
Status: stable
Date: 2026-05-14
---

# Architecture

- **Last Updated**: 2026-05-14
- **Scope**: derived architecture reading surfaces for the current repository
- **Status**: Active
- **Reference map**: This document

`docs/architecture` is a governed reading surface, not a second source of truth. It explains the
current package and runtime shape after the binding authorities have already spoken.

Use the smallest authoritative surface that answers the question:

1. [Tao Source Text](../../system/tao.md) for judgment, boundaries, compression, and evidence.
1. [OpenSpec specs](../../openspec/specs/README.md) and
   [OpenSpec change guidance](../../openspec/changes/README.md) for live behavior and change
   lifecycle.
1. [ADR Index](../adr/adr-index.md) for architecture decisions.
1. [DEC Index](../dec/dec-index.md) for tooling, collaboration, and operating-process decisions.
1. Package sources and package READMEs for implemented module truth.
1. This directory for compressed explanation and navigation.

## Authority Trace

This reference map is derived from the repository authority chain, especially
[`system/tao.md`](../../system/tao.md), [OpenSpec](../../openspec/specs/README.md),
[ADR](../adr/adr-index.md), [DEC](../dec/dec-index.md), package sources, and package READMEs. It is
not an independent behavior contract.

## Corpus

The active architecture corpus is intentionally flat. Top-level files are the canonical entry
points; same-named section directories, phase folders, generated evidence appendices, and copied API
manuals are not part of the architecture contract.

| Document                                                     | Owns                                                                                      |
| ------------------------------------------------------------ | ----------------------------------------------------------------------------------------- |
| [Framework Overview](framework-overview.md)                  | Authority order, package topology, runtime map, and first reading path                    |
| [Architecture Layers](architecture-layers.md)                | Derived layers, data flow, dependency direction, and concurrency posture                  |
| [Type System](type-system.md)                                | Type variables, Result/Effect/Computation contracts, dependency markers, and key identity |
| [Implementation Reference](implementation-reference.md)      | Concrete module map and implementation boundaries                                         |
| [Lifecycle and Diagnostics](lifecycle-and-diagnostics.md)    | Registration, execution, scopes, plan cache, diagnostics, and observability routing       |
| [Implementation Roadmap Boundary](implementation-roadmap.md) | Boundary for historical roadmap links and future planning placement                       |

## Governance Rules

- Keep architecture documents as concise summaries over current authorities; do not paste large code
  listings or generated status evidence into this directory.
- Keep all active architecture documents at this directory level. Do not add same-named section
  trees, phase folders, generated evidence appendices, or copied API manuals.
- Use explicit package submodule imports in examples. Package roots export no public API.
- The only approved Python portability boundary is
  [`packages/di-effect-compat`](../../packages/di-effect-compat/README.md), governed by
  [`.config/tooling/repo/python_portability_authority.toml`][ref-1]. Do not document removed
  persistent-map aliases or package-root forwarding imports.
- Do not place delivery phase plans in architecture. Current change intent belongs in OpenSpec;
  execution plans belong under planning or operations surfaces.
- Mermaid diagrams are not used in this corpus. If a future architecture change truly requires one,
  add the smallest diagram possible and validate it with the docs Mermaid command before closeout.

## Update Flow

When implementation behavior changes, update the authority first:

1. OpenSpec for live behavior or acceptance semantics.
1. ADR for architecture boundary or package ontology changes.
1. DEC for tooling or process rules under stable architecture.
1. Package source and package README for implemented module truth.
1. This architecture corpus for derived explanation.

Before closeout, run the focused architecture and governance checks:

```sh
./di-effect docs sync registry docs/architecture
./di-effect docs toctree
./di-effect docs check fast docs/architecture
./di-effect repo check governance agent-directives
```

Back: [SSOT Design Documentation](../README.md)

[ref-1]: ../../.config/tooling/repo/python_portability_authority.toml
