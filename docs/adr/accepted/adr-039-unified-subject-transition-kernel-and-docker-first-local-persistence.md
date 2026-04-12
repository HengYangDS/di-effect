# ADR-039: Unified Subject-Transition Kernel and Docker-First Local Persistence

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-04-07
- **Updated**: 2026-04-07
- **Latest Version**: 1.0
- **Scope**: [di-effect](../../../README.md) / Global / Repository Kernel
- **Constraints**: See [Constraints](#constraints)
- **Last Updated**: 2026-04-07
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR compresses repo-wide governance, collaboration, and local runtime
> persistence into one kernel contract. It does not redefine the accepted
> [`di-effect-core`](../../../packages/di-effect-core/README.md) Layer 0-4 semantic model from
> [ADR-002](adr-002-effect-five-layer.md).

<<<<<<< HEAD
______________________________________________________________________

## Background

The repository already expresses the need for one semantic center. `system/tao.md` now carries the
kernel source text, constitution, and Chronicle boundary. At the same time, active execution still
contains bootstrap residue, work-tracking residue, fixed-seat residue, and multiple projection
surfaces that continue to behave like partial semantic centers.

That mismatch is not cosmetic. It causes repeated parallel implementations, repeated prose,
diffuse ownership, and drift between stated principles and what the system actually makes easy.

______________________________________________________________________

## Problem Statement

**Core Question**: What is the minimal repo-wide kernel that preserves full expressive power while
making reuse, compaction, Docker-first runtime ownership, and local-first parallel collaboration
hard constraints instead of advisory preferences?

### First-Principles Requirements - Invariants

- **Kernel invariant**: repo-wide governance must reduce to one kernel, not many parallel centers.
- **Subject invariant**: one semantic subject has one canonical owner surface.
- **Transition invariant**: all governed change is modeled as judged transition.
- **Chronicle invariant**: judged execution fact has one canonical memory path.
- **Compaction invariant**: repeated parallel explanations and implementations must converge.
- **Parallelism invariant**: local human + agent parallel execution must remain worktree-based.
- **Projection invariant**: GitLab, reports, catalogs, and generated files remain projection, not
  semantic truth.
- **Runtime boundary invariant**: repo-owned local runtime services remain Docker-first.
- **Persistence invariant**: repo-owned local PostgreSQL, when canonical to a runtime stack, runs
  in Docker and persists under `var/tools/<stack>/`; host-native local PostgreSQL is non-canonical.

### Functional Requirements

- Preserve `OpenSpec` as normative change authoring.
- Preserve `git worktree` as the tracked local parallel mutation substrate.
- Preserve GitLab as the remote collaboration, CI, review, and rebuild surface.
- Allow `YouTrack` retirement without damaging kernel integrity.
- Allow dynamic worker counts without a fixed seat ontology.
- Enforce reuse and compaction earlier than review and scheduled cleanup.

### Non-Goals

- Introducing a second durable workflow platform alongside Temporal.
- Introducing a giant centralized metadata dump.
- Making GitLab or any remote provider the kernel truth owner.

______________________________________________________________________

## Constraints

- **Compatibility**: current runtime and package behavior must remain functional during migration.
- **OpenSpec authority**: live behavior and change intent remain in `openspec/specs/` and
  `openspec/changes/`.
- **Locality**: owner truth stays close to its natural surface.
- **Docker-first**: repo-owned local runtime ownership remains containerized.
- **Local-first**: local human + agents execution must work even when remote projection is absent.

______________________________________________________________________

## Decision

**Selected Approach**: Adopt one repo-wide kernel composed of `Tao + Subject + Transition + Chronicle`.

### Kernel Meaning

| Kernel term  | Role                                    |
| ------------ | --------------------------------------- |
| `Tao`        | objective function and invariants       |
| `Subject`    | governed semantic object with one owner |
| `Transition` | judged change over one or more subjects |
| `Chronicle`  | canonical memory of judged execution    |

### Required Constitution

1. **Resolve Before Create**: no new governed object may be created before subject resolution.
1. **One Subject One Owner**: each subject has exactly one canonical owner surface.
1. **Mandatory Reuse Decision**: each transition declares `reuse`, `extend`, `extract`, or `new`.
1. **Compaction by Default**: repeated parallel explanations or implementations generate explicit
   compaction work instead of open-ended residue.
1. **Repeat Failure Must Move Left**: repeated late failures must become constructors, templates,
   static checks, or expiring waivers.
1. **Worktree Parallelism**: tracked local parallel work happens in `task/*` worktrees; fixed seat
   counts are not architectural truth.
1. **GitLab Projection**: GitLab is the canonical remote projection surface for branch review, CI,
   merge, and disaster-rebuild assistance.
1. **Docker-First Local Persistence**: repo-owned local PostgreSQL for canonical runtime stacks
   runs in Docker and persists to `var/tools/<stack>/`; host-native local database services are
   compatibility residue only.

### Collaboration Model

- `Human + coordinator + dynamic workers` replaces fixed seat counts.
- Local execution coordination remains worktree-first and lease-based.
- GitLab remains the remote projection and collaboration plane.
- `YouTrack` is retired from the canonical architecture and may remain only as compatibility residue
  until deletion.

### Runtime Model

- Temporal remains the durable transition executor.
- Canonical local runtime services remain Docker-first.
- Repo-owned PostgreSQL used by canonical runtime stacks is containerized.
- Runtime data that must survive container restart belongs under `var/tools/<stack>/`.
- JSONL exports, reports, and dashboards are projections of Chronicle or runtime state, never the
  truth center.

______________________________________________________________________

## Rationale

### Why Subject Must Be First-Class

Current governance can route paths to claims, but it does not govern semantic duplication strongly
enough. Without `Subject`, the system cannot reliably detect that many files are re-expressing or
re-implementing the same thing.

### Why Worktree Beats Fixed Seats

Parallelism is real, but fixed seat counts are not essential. `git worktree` provides the durable
local mutation boundary. Dynamic worker counts preserve expressiveness without baking historical
org structure into the kernel.

### Why Docker-Managed PostgreSQL Is Canonical

Docker-first is not satisfied by running only application logic in containers while letting
repo-owned local databases float outside the runtime boundary. If PostgreSQL is canonical to local
runtime operation, it must be a Docker-managed service. Otherwise the repository maintains a split
runtime authority and drift-prone setup path.

### Why GitLab Remains

GitLab is not kernel truth, but it is the right remote projection surface: versioned branches,
merge requests, pipelines, discussion, and recoverable remote state. Removing GitLab would reduce
real collaborative capability. Removing `YouTrack` does not.

______________________________________________________________________

## Impact Assessment

### Advantages

- Stronger reuse and compaction pressure.
- Clearer boundary between truth, projection, and runtime substrate.
- Less semantic sprawl from fixed seats and extra control-plane centers.
- More principled Docker-first behavior for canonical local persistence.
- Better disaster-rebuild story through GitLab projection plus local runtime exports.

### Risks and Mitigations

| Risk                                                    | Impact                        | Level  | Mitigation                                                              |
| ------------------------------------------------------- | ----------------------------- | ------ | ----------------------------------------------------------------------- |
| Migration leaves partial residue for a time             | mixed old/new language        | Medium | make residue explicit, bounded, and ordered by migration wave           |
| Tooling still assumes `YouTrack` or fixed seats         | policy drift during migration | Medium | keep compatibility residue until runtime consumers are removed          |
| Containerized PostgreSQL bind mount surprises operators | local setup adjustments       | Medium | document canonical path and keep recovery tooling explicit              |
| Chronicle durability migration takes more than one wave | temporary dual-export period  | Medium | keep JSONL projection during migration while converging canonical store |

______________________________________________________________________

## Alternatives

| Option                                              | Assessment                                                             | Conclusion  |
| --------------------------------------------------- | ---------------------------------------------------------------------- | ----------- |
| Keep existing control-plane mesh                    | preserves current duplication and residue pressure                     | Not adopted |
| Event store + policy engine as new center           | substrate-first; still not enough for subject ownership and compaction | Not adopted |
| Fixed seats + external task tracker as architecture | unnecessary ontology and replaceable execution detail                  | Not adopted |

______________________________________________________________________

## References

- [ADR-002](adr-002-effect-five-layer.md): Five-Layer Effect Architecture
- [ADR-038](adr-038-repo-ontology-and-projection-control-plane.md): Repo Ontology and Projection Control Plane
- [BP-023](../../operations/blueprint/bp-023-claim-centric-living-system-blueprint.md): Subject-Transition Kernel Blueprint
- [BP-024](../../operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md): Kernel Coverage And Convergence Map
- [Temporal Runtime Playbook](../../guides/reference/temporal-migration-playbook.md)
- [Docker FIRST Runtime Governance Roadmap](../../guides/reference/docker-first-runtime-governance-roadmap.md)

______________________________________________________________________
||||||| cdf0a5b61
=======
---

## Background

The repository already expresses the need for one semantic center. `system/tao.md` now carries the
kernel source text, constitution, and Chronicle boundary. At the same time, active execution still
contains bootstrap residue, work-tracking residue, fixed-seat residue, and multiple projection
surfaces that continue to behave like partial semantic centers.

That mismatch is not cosmetic. It causes repeated parallel implementations, repeated prose,
diffuse ownership, and drift between stated principles and what the system actually makes easy.

---

## Problem Statement

**Core Question**: What is the minimal repo-wide kernel that preserves full expressive power while
making reuse, compaction, Docker-first runtime ownership, and local-first parallel collaboration
hard constraints instead of advisory preferences?

### First-Principles Requirements - Invariants

- **Kernel invariant**: repo-wide governance must reduce to one kernel, not many parallel centers.
- **Subject invariant**: one semantic subject has one canonical owner surface.
- **Transition invariant**: all governed change is modeled as judged transition.
- **Chronicle invariant**: judged execution fact has one canonical memory path.
- **Compaction invariant**: repeated parallel explanations and implementations must converge.
- **Parallelism invariant**: local human + agent parallel execution must remain worktree-based.
- **Projection invariant**: GitLab, reports, catalogs, and generated files remain projection, not
  semantic truth.
- **Runtime boundary invariant**: repo-owned local runtime services remain Docker-first.
- **Persistence invariant**: repo-owned local PostgreSQL, when canonical to a runtime stack, runs
  in Docker and persists under `var/tools/<stack>/`; host-native local PostgreSQL is non-canonical.

### Functional Requirements

- Preserve `OpenSpec` as normative change authoring.
- Preserve `git worktree` as the tracked local parallel mutation substrate.
- Preserve GitLab as the remote collaboration, CI, review, and rebuild surface.
- Allow `YouTrack` retirement without damaging kernel integrity.
- Allow dynamic worker counts without a fixed seat ontology.
- Enforce reuse and compaction earlier than review and scheduled cleanup.

### Non-Goals

- Introducing a second durable workflow platform alongside Temporal.
- Introducing a giant centralized metadata dump.
- Making GitLab or any remote provider the kernel truth owner.

---

## Constraints

- **Compatibility**: current runtime and package behavior must remain functional during migration.
- **OpenSpec authority**: live behavior and change intent remain in `openspec/specs/` and
  `openspec/changes/`.
- **Locality**: owner truth stays close to its natural surface.
- **Docker-first**: repo-owned local runtime ownership remains containerized.
- **Local-first**: local human + agents execution must work even when remote projection is absent.

---

## Decision

**Selected Approach**: Adopt one repo-wide kernel composed of `Tao + Subject + Transition + Chronicle`.

### Kernel Meaning

| Kernel term  | Role                                    |
| ------------ | --------------------------------------- |
| `Tao`        | objective function and invariants       |
| `Subject`    | governed semantic object with one owner |
| `Transition` | judged change over one or more subjects |
| `Chronicle`  | canonical memory of judged execution    |

### Required Constitution

1. **Resolve Before Create**: no new governed object may be created before subject resolution.
1. **One Subject One Owner**: each subject has exactly one canonical owner surface.
1. **Mandatory Reuse Decision**: each transition declares `reuse`, `extend`, `extract`, or `new`.
1. **Compaction by Default**: repeated parallel explanations or implementations generate explicit
   compaction work instead of open-ended residue.
1. **Repeat Failure Must Move Left**: repeated late failures must become constructors, templates,
   static checks, or expiring waivers.
1. **Worktree Parallelism**: tracked local parallel work happens in `task/*` worktrees; fixed seat
   counts are not architectural truth.
1. **GitLab Projection**: GitLab is the canonical remote projection surface for branch review, CI,
   merge, and disaster-rebuild assistance.
1. **Docker-First Local Persistence**: repo-owned local PostgreSQL for canonical runtime stacks
   runs in Docker and persists to `var/tools/<stack>/`; host-native local database services are
   compatibility residue only.

### Collaboration Model

- `Human + coordinator + dynamic workers` replaces fixed seat counts.
- Local execution coordination remains worktree-first and lease-based.
- GitLab remains the remote projection and collaboration plane.
- `YouTrack` is retired from the canonical architecture and may remain only as compatibility residue
  until deletion.

### Runtime Model

- Temporal remains the durable transition executor.
- Canonical local runtime services remain Docker-first.
- Repo-owned PostgreSQL used by canonical runtime stacks is containerized.
- Runtime data that must survive container restart belongs under `var/tools/<stack>/`.
- JSONL exports, reports, and dashboards are projections of Chronicle or runtime state, never the
  truth center.

---

## Rationale

### Why Subject Must Be First-Class

Current governance can route paths to claims, but it does not govern semantic duplication strongly
enough. Without `Subject`, the system cannot reliably detect that many files are re-expressing or
re-implementing the same thing.

### Why Worktree Beats Fixed Seats

Parallelism is real, but fixed seat counts are not essential. `git worktree` provides the durable
local mutation boundary. Dynamic worker counts preserve expressiveness without baking historical
org structure into the kernel.

### Why Docker-Managed PostgreSQL Is Canonical

Docker-first is not satisfied by running only application logic in containers while letting
repo-owned local databases float outside the runtime boundary. If PostgreSQL is canonical to local
runtime operation, it must be a Docker-managed service. Otherwise the repository maintains a split
runtime authority and drift-prone setup path.

### Why GitLab Remains

GitLab is not kernel truth, but it is the right remote projection surface: versioned branches,
merge requests, pipelines, discussion, and recoverable remote state. Removing GitLab would reduce
real collaborative capability. Removing `YouTrack` does not.

---

## Impact Assessment

### Advantages

- Stronger reuse and compaction pressure.
- Clearer boundary between truth, projection, and runtime substrate.
- Less semantic sprawl from fixed seats and extra control-plane centers.
- More principled Docker-first behavior for canonical local persistence.
- Better disaster-rebuild story through GitLab projection plus local runtime exports.

### Risks and Mitigations

| Risk                                                    | Impact                        | Level  | Mitigation                                                              |
| ------------------------------------------------------- | ----------------------------- | ------ | ----------------------------------------------------------------------- |
| Migration leaves partial residue for a time             | mixed old/new language        | Medium | make residue explicit, bounded, and ordered by migration wave           |
| Tooling still assumes `YouTrack` or fixed seats         | policy drift during migration | Medium | keep compatibility residue until runtime consumers are removed          |
| Containerized PostgreSQL bind mount surprises operators | local setup adjustments       | Medium | document canonical path and keep recovery tooling explicit              |
| Chronicle durability migration takes more than one wave | temporary dual-export period  | Medium | keep JSONL projection during migration while converging canonical store |

---

## Alternatives

| Option                                              | Assessment                                                             | Conclusion  |
| --------------------------------------------------- | ---------------------------------------------------------------------- | ----------- |
| Keep existing control-plane mesh                    | preserves current duplication and residue pressure                     | Not adopted |
| Event store + policy engine as new center           | substrate-first; still not enough for subject ownership and compaction | Not adopted |
| Fixed seats + external task tracker as architecture | unnecessary ontology and replaceable execution detail                  | Not adopted |

---

## References

- [ADR-002](adr-002-effect-five-layer.md): Five-Layer Effect Architecture
- [ADR-038](adr-038-repo-ontology-and-projection-control-plane.md): Repo Ontology and Projection Control Plane
- [BP-023](../../operations/blueprint/bp-023-claim-centric-living-system-blueprint.md): Subject-Transition Kernel Blueprint
- [BP-024](../../operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md): Kernel Coverage And Convergence Map
- [Temporal Runtime Playbook](../../guides/reference/temporal-migration-playbook.md)
- [Docker FIRST Runtime Governance Roadmap](../../guides/reference/docker-first-runtime-governance-roadmap.md)

---
>>>>>>> dev

## Version History

| Version | Date       | Change                                                              |
| ------- | ---------- | ------------------------------------------------------------------- |
| 1.0     | 2026-04-07 | Initial acceptance of the subject-transition kernel and persistence |
