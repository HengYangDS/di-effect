---
Status: stable
Date: 2026-04-14
---

# Core Documents Index

- **Last Updated**: 2026-04-11
- **Scope**: current core design documents
- **Status**: Active
- **Reference map**: This document

Architecture is a derived reading surface under the Tao system. Start with
[Docs Index](../README.md) and [Tao Source Text](../../system/tao.md) when the question is about
kernel truth, subject ownership, or package ontology. Use this index after that kernel chain is
already clear.

## Documents

Large architecture references may use same-named section folders. Always use the parent Markdown
file as the canonical entry point.

| Document                                                                | Description                                                  |
| ----------------------------------------------------------------------- | ------------------------------------------------------------ |
| [Framework Overview](framework-overview.md)                             | Project status, quick start, examples, FAQ, glossary         |
| [Architecture Layers](architecture-layers.md)                           | Five-layer architecture, DSL, concurrency, data flow         |
| [Type System](type-system.md)                                           | Core types, advanced types, constraints, generics            |
| [Implementation Reference](implementation-reference.md)                 | DI system, utilities, hooks, testing standards               |
| [Lifecycle, Compilation, and Diagnostics](lifecycle-and-diagnostics.md) | Compilation/cache entrypoint and diagnostics routing         |
| [Lifecycle and Diagnostics](lifecycle-and-diagnostics-runtime.md)       | Constructor injection, Lazy[T], lifecycle, error diagnostics |
| [Implementation Roadmap](implementation-roadmap.md)                     | Phased plan (MVP → production), optimization, policy engine  |

Back: [SSOT Design Documentation](../README.md)
