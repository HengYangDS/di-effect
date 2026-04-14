# Proposal: Land Tao System Kernel - Phase 4 Fold (Package Topology Convergence)

---

## Why

The repository currently has several "thin residue" and "fragmented capability" packages that add no semantics but increase ontology inflation and dependency complexity. According to BP-026 Phase 4, these staging shells must be erased once their residue is fully absorbed into the kernel, stdlib, or appropriate capability host.

---

## What Changes

In scope:

- **Group Core/Foundation Fold**: Folding `di-effect-surface`, `di-effect-collections`, `di-effect-text`, `di-effect-async`, `di-effect-fp`, `di-effect-serialization`, `di-effect-system`, `di-effect-validators`, `di-effect-api`, `di-effect-web` into kernel or stdlib.
- **Group Capability Fold (Group B)**: Folding `di-effect-reactive`, `di-effect-saga`, `di-effect-stream` into `di-effect-orchestration`.
- **Group Capability Fold (Group A)**: Folding `di-effect-dataeng`, `di-effect-dataframe`, `di-effect-distributed` into `di-effect-data`.
- **Perf Dissolution**: Dissolving `di-effect-perf` into `di-effect-core.runtime` (Resilience, Caching, Optimization).
- **Governance**: Updating all governance configs (Metadata, Contracts) and architecture models (LikeC4) to reflect the erased packages.
- **Blocking Governance**: Activating Phase 3 blocking gates in pre-commit.

Out of scope:

- Consolidating large capability packages (e.g., `di-effect-ai`, `di-effect-security`) which is planned for later phases.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one
active change at a time. Then make the reuse decision explicit with `reuse=`.

### Modified Capabilities

- `kernel-runtime`: subject=invocation-async-perf; reuse=extend; change=Absorb protocol-neutral invocation context, async primitives, and performance/resilience helpers from folded packages.
- `stdlib-utilities`: subject=text-collections-serialization; reuse=extend; change=Absorb bidict, text formatting, serialization, and system helpers from thin shell packages.
- `orchestration-capability`: subject=events-saga-stream; reuse=extract; change=Absorb event sourcing, saga orchestration, and streaming runtime from folded capability packages.
- `data-capability`: subject=data-engineering; reuse=extend; change=Absorb data engineering, dataframe adapters, and distributed data logic into the unified data domain.

---

## Impact

- Affected code/tests:
  - All folded package source files migrated to new locations.
  - All unit tests migrated to corresponding unit test suites.
  - Global import path updates across the repository.

- Interfaces, migrations, or operational risks:
  - Breaking changes for external consumers of folded packages. All internal consumers have been synchronized.
