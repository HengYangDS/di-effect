---
Status: stable
Date: 2026-05-14
---

# Core Documents Index

- **Last Updated**: 2026-05-14
- **Scope**: architecture reading surfaces for the current repository
- **Status**: Active
- **Reference map**: This document

Architecture is a derived reading surface under the Tao system. It explains the current repository
shape, compresses design intent, and points to the canonical source for each contract. It is not a
second truth center.

When a question is about judgment, subject ownership, package ontology, or change lifecycle, start
with [Tao Source Text](../../system/tao.md), [ADR Index](../adr/adr-index.md),
[DEC Index](../dec/README.md), and [OpenSpec change guidance](../../openspec/changes/README.md). Use
this index after that authority chain is clear.

Current implementation truth lives in package sources and package READMEs. Historical roadmap
documents remain useful as design provenance, but they do not override current code, ADRs, DECs, or
OpenSpec specs.

## Documents

Large architecture references may use same-named section folders. Always use the parent Markdown
file as the canonical entry point.

| Document                                                                | Description                                                             |
| ----------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| [Framework Overview](framework-overview.md)                             | Current architecture map, authority order, package topology, entry path |
| [Architecture Layers](architecture-layers.md)                           | Five-layer architecture, DSL, concurrency, data flow                    |
| [Type System](type-system.md)                                           | Core types, advanced types, constraints, generics                       |
| [Implementation Reference](implementation-reference.md)                 | Concrete module references for DI, utilities, hooks, testing standards  |
| [Lifecycle, Compilation, and Diagnostics](lifecycle-and-diagnostics.md) | Compilation/cache entrypoint and diagnostics routing                    |
| [Lifecycle and Diagnostics](lifecycle-and-diagnostics-runtime.md)       | Constructor injection, `Lazy[T]`, lifecycle, error diagnostics          |
| [Implementation Roadmap](implementation-roadmap.md)                     | Historical phase plan plus current optimization and policy guide map    |

Back: [SSOT Design Documentation](../README.md)
