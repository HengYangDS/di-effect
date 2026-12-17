---
Status: stable
Date: 2026-05-14
subject: di-effect:docs:architecture
role: index
state: canonical
relations:
  part_of: ../README.md
---

# Architecture

These pages explain how the packages and the core runtime are built. They describe the code. The
code, the [OpenSpec specs](../../openspec/specs/README.md) and the package READMEs decide what the
product does, and the [decision records](../decisions/README.md) keep the reasons.

- [Framework Overview](framework-overview.md): the nine packages, the modules of the core runtime
  and a first example.
- [Architecture Layers](architecture-layers.md): the five layers of the core, the path of one run,
  the dependency direction between the packages and the three injector variants.
- [Type System](type-system.md): the type variables, `Result`, `Effect`, `Computation`, the
  dependency keys and the markers.
- [Implementation Reference](implementation-reference.md): the modules of each subject of the core,
  and the source tree of each other package.
- [Lifecycle and Diagnostics](lifecycle-and-diagnostics.md): registration, compilation, execution,
  scopes, the plan cache and where each diagnostic signal comes from.
- [Decision Appendices](decision-appendices/README.md): the diagrams, sketches and tables that
  accompany the decision records.
