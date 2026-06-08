# Design: Package Topology Core Convergence

---

## Context

The active architecture already establishes:

1. `di-effect-core` owns the execution substrate;
1. whole-repo terminal work should lower through DI-Effect grammar;
1. packages are derived runtime shells rather than the system model; and
1. EventBus and Clock are core runtime capabilities.

The remaining gap is operational: the repository has many real physical packages, and broad "clean
architecture" package movement would be dangerous unless every move names a subject owner, effect
boundary, event/clock boundary, import contract, and deletion target.

---

## Decision

Add BP-039 and a package-isolation spec delta.

The new authority states:

1. use the current physical package role matrix before moving code;
1. keep semantics in owner packages, not parser shells, adapters, tooling, or observability;
1. route governance runtime behavior through `di-effect-governance` and core DI-Effect services;
1. keep provider SDKs and payload translation in adapters;
1. admit a new package only when it removes a duplicated owner or execution dialect; and
1. require topology migrations to prove deletion, metadata/import boundaries, and effect/event/clock
   behavior when runtime behavior changes.

---

## Alternatives Considered

### Move Everything Into Terminal Package Names Immediately

Rejected. Physical moves without subject cards, style audit, proof, and deletion tests would create
new aliases and new search space for agents while leaving old execution dialects alive.

### Keep Current Package Layout Without A Role Matrix

Rejected. The current package set can continue to work, but without a role matrix maintainers have
no clear way to decide whether a behavior belongs in core, contracts, governance, data, surface,
adapters, or tooling.

### Add A New `di-effect-runtime` Package

Rejected for this phase. The runtime substrate already belongs in `di-effect-core`, with domain
runtime programs in their owner packages. A new runtime package would need a deletion proof and a
clear subject that cannot live in the current owners.
