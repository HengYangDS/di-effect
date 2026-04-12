# ADR-040: Package Topology and Canonical Host Convergence

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-04-11
- **Updated**: 2026-04-11
- **Latest Version**: 1.2
- **Scope**: [di-effect](../../../README.md) / Global / Package Topology
- **Constraints**: See [Constraints](#constraints)
- **Last Updated**: 2026-04-11
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines which current top-level packages remain active hosts,
> which are migration residue, and how the live machine SSOT describes them. It narrows and
> operationalizes the ecosystem layout from
> [ADR-020](adr-020-enterprise-architecture.md) using the repo-wide kernel constraints from
> [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md).

<<<<<<< HEAD
---

## Background

The repository has accumulated too many thin top-level packages. Several of them carry only a small
slice of code and do not represent an independent ontology. That creates three recurring failures:

- repeated implementation of the same capability across packages
- repeated documentation explaining overlapping package boundaries
- weak front-loaded checks because package sprawl is treated as neutral instead of exceptional

This violates the repository Tao directly. `One Subject One Owner` and `Compaction by Default`
cannot hold if every reusable helper is allowed to become a new package root.

The repository also has a second package-shape failure: the package list contains both the
self-hosting repository system and the `di-effect` capability system, but older metadata flattened
them into one unlabeled axis. That made it too easy to confuse governance/build packages with
capability packages and too hard to identify temporary surface and adapter shells.

---

## Problem Statement

**Core Question**: What current-state package topology preserves full capability coverage while
minimizing top-level semantic entities, maximizing reuse, and making package convergence
machine-enforceable?

### First-Principles Requirements - Invariants

- **Ontology invariant**: a top-level package exists only when it owns a distinct semantic subject.
- **Owner invariant**: one semantic subject has one canonical top-level host.
- **Compaction invariant**: thin top-level shells must fold into a canonical host instead of
  persisting indefinitely.
- **Track invariant**: package metadata must distinguish shared substrate, repository self-hosting
  system, and `di-effect` capability packages.
- **Projection invariant**: publishability is not sufficient justification for a new package root.
- **Machine invariant**: topology decisions must live in a machine-readable SSOT, not only in prose.

### Non-Goals

- Creating a new umbrella package.
- Preserving every historical package as a long-lived first-class entity.
- Adding compatibility aliases as a permanent architecture layer.

---

## Constraints

- **Kernel alignment**: package ownership must align with `Tao + Subject + Transition + Chronicle`
  from [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md).
- **Ecosystem continuity**: [ADR-020](adr-020-enterprise-architecture.md) remains valid at the
  ecosystem-layer level, but its package panorama is narrowed by this ADR.
- **No semantic loss**: convergence may reduce package count and surface area, but not functional
  coverage or expressive power.
- **Migration realism**: packages marked `fold` may temporarily continue to exist during migration,
  but they are residue and not target-state truth.

---

## Decision

**Selected Approach**: Keep a small set of active hosts, mark thin packages as `fold` into those
hosts, mark non-cohesive residue buckets as `dissolve`, and move the live machine SSOT to a minimal
two-axis topology model: `track + role`.

The machine SSOT for this topology is
[`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml).

### Topology Contract

Each tracked package row declares:

- `track`: one of `shared`, `system`, `capability`
- `role`: one of `kernel`, `foundation`, `contracts`, `subject`, `surface`, `adapter`,
  `operations`, `proof`
- `disposition`: `keep`, `fold`, or `dissolve`
- `target`: required when `disposition = "fold"`
- `reason`: explicit convergence rationale

`keep` means the package is an active current-state host. It may be a target-state canonical host
or a temporary staging shell while a future shared host is being formed.

`fold` means the package is migration residue that converges into one active host.

`dissolve` means the package is residue that must disappear through redistribution rather than by
folding into one host.

### Active Host Rule

A package remains top-level only when it is an active host on the current physical surface. That
host may still be a staging shell, but it must be explicit.

---

## Active Hosts

The following packages remain active top-level hosts on the current physical surface:

| Track        | Role         | Package                   | Current meaning                                                              |
| ------------ | ------------ | ------------------------- | ---------------------------------------------------------------------------- |
| `shared`     | `kernel`     | `di-effect-core`          | semantic kernel and reusable primitives                                      |
| `shared`     | `foundation` | `di-effect-compat`        | compatibility boundary                                                       |
| `shared`     | `foundation` | `di-effect-stdlib`        | shared utility substrate                                                     |
| `shared`     | `contracts`  | `di-effect-contracts`     | provider-neutral declarations, schemas, manifests, and normalization         |
| `shared`     | `surface`    | `di-effect-surface`       | canonical shared invocation host                                             |
| `capability` | `subject`    | `di-effect-ai`            | agentic and model-integrated capability                                      |
| `capability` | `subject`    | `di-effect-data`          | data modeling and quality capability                                         |
| `capability` | `subject`    | `di-effect-observability` | metrics, tracing, and runtime observation                                    |
| `capability` | `subject`    | `di-effect-orchestration` | evented orchestration and workflow execution                                 |
| `capability` | `subject`    | `di-effect-security`      | security capability                                                          |
| `system`     | `subject`    | `di-effect-governance`    | repository self-hosting semantics: policy, chronicle, lineage, collaboration |
| `system`     | `operations` | `di-effect-tooling`       | automation, packaging, docsops, checks, and generation                       |
| `system`     | `surface`    | `di-effect-cli`           | canonical local human and agent surface for the repository system            |
| `shared`     | `adapter`    | `di-effect-db`            | current persistence-adapter staging host until `di-effect-adapters` exists   |
| `shared`     | `adapter`    | `di-effect-cloud`         | current cloud-adapter staging host until `di-effect-adapters` exists         |
| `shared`     | `proof`      | `di-effect-test`          | shared verification host                                                     |

---

## Fold And Dissolve Targets

The following packages are not independent roots and must converge into active hosts or dissolve:

| Package                   | Disposition | Target                    | Rationale                                                         |
| ------------------------- | ----------- | ------------------------- | ----------------------------------------------------------------- |
| `di-effect-async`         | `fold`      | `di-effect-core`          | async execution is shared kernel semantics                        |
| `di-effect-collections`   | `fold`      | `di-effect-stdlib`        | generic collections are utility substrate                         |
| `di-effect-fp`            | `fold`      | `di-effect-core`          | functional algebra is shared kernel semantics                     |
| `di-effect-serialization` | `fold`      | `di-effect-stdlib`        | serialization is utility substrate                                |
| `di-effect-system`        | `fold`      | `di-effect-stdlib`        | system helpers are utility substrate                              |
| `di-effect-text`          | `fold`      | `di-effect-stdlib`        | text helpers are utility substrate                                |
| `di-effect-validators`    | `fold`      | `di-effect-stdlib`        | validation helpers are utility substrate                          |
| `di-effect-dataeng`       | `fold`      | `di-effect-data`          | data engineering is one execution face of the data domain         |
| `di-effect-dataframe`     | `fold`      | `di-effect-data`          | dataframe adapters are one data-engineering slice                 |
| `di-effect-distributed`   | `fold`      | `di-effect-data`          | distributed execution is one data-engineering slice               |
| `di-effect-events`        | `fold`      | `di-effect-orchestration` | events are orchestration transitions                              |
| `di-effect-reactive`      | `fold`      | `di-effect-orchestration` | reactive coordination is orchestration                            |
| `di-effect-saga`          | `fold`      | `di-effect-orchestration` | saga semantics belong to orchestration                            |
| `di-effect-stream`        | `fold`      | `di-effect-orchestration` | streaming coordination belongs to orchestration                   |
| `di-effect-perf`          | `dissolve`  | none                      | caching/resilience/optimization residue must redistribute cleanly |

---

## Operational Consequences

### Required Checks

- Every package in `packages/` must have a topology row.
- Every topology row must declare exactly one `track` and one `role`.
- No `fold` target may point to a package that does not exist.
- Every `fold` target must exist and itself be `keep`.
- `dissolve` rows may not declare a single target.
- The canonical package remains `di-effect-core` and must be `shared`, `kernel`, and `keep`.

### Refactor Policy

- New reusable primitives default to existing active hosts.
- A new top-level package requires proof that no current active host owns the subject.
- Migration work should remove imports, docs, tests, and examples from folded or dissolved
  packages until they disappear as if they never existed.

---

## Rationale

### Why Not Keep Thin Packages

Packaging cost is not the same as semantic legitimacy. Thin packages increase local reasoning cost,
documentation volume, and dependency drift while providing little actual isolation.

### Why Not Use One Flat Package Axis

One flat position label cannot distinguish the repository's self-hosting system packages from the
`di-effect` capability packages. The correct move is a minimal two-axis model: `track + role`.

### Why Web/API Shells And Adapter Staging Hosts Stay Separate For Now

`di-effect-surface` now exists physically and owns the shared invocation kernel. `di-effect-api`
and `di-effect-web` therefore become fold-target shells around transport-specific concerns, while
`di-effect-cli` remains the canonical local surface for the repository system rather than a shared
surface root. `di-effect-db` and `di-effect-cloud` still remain current-state hosts only because
the shared `adapter` package does not yet exist physically.

### Why `di-effect-perf` Dissolves

`di-effect-perf` is not a stable package subject. It is a historical residue bucket spanning shared
substrate, observability, and provider adapters. Treating it as `keep` would preserve duplication.

---

## Impact Assessment

### Advantages

- Stronger SSOT/DRY enforcement at the package boundary.
- Clearer package ownership and easier reuse decisions during planning.
- Dual-track package meaning is now machine-readable instead of implied.
- Less duplicated prose across docs, READMEs, and examples.
- Smaller long-term maintenance surface without reducing capability coverage.

### Risks and Mitigations

| Risk                                 | Impact                     | Level  | Mitigation                                                                 |
| ------------------------------------ | -------------------------- | ------ | -------------------------------------------------------------------------- |
| migration spans multiple waves       | temporary dual surfaces    | Medium | mark fold/dissolve packages explicitly as residue and delete aggressively  |
| teams keep coding against residue    | repeated wheel reinvention | Medium | front-load policy checks and update examples/tests first                   |
| host packages become dumping grounds | degraded cohesion          | Medium | keep host boundaries tied to semantic subjects, not convenience            |
| staging hosts linger too long        | target-state drift         | Medium | keep ADR-041 as the target-state package ontology and delete staging hosts |

---

## Alternatives

| Option                                      | Assessment                                            | Conclusion  |
| ------------------------------------------- | ----------------------------------------------------- | ----------- |
| Keep current package panorama               | preserves fragmentation and duplicated semantics      | Not adopted |
| Add more package categories without folding | more taxonomy, same sprawl                            | Not adopted |
| Keep a single flat package-axis label       | hides the dual-track package reality                  | Not adopted |
| Collapse everything into one package        | destroys important capability and delivery boundaries | Not adopted |

---

## References

- [ADR-020](adr-020-enterprise-architecture.md): Enterprise Architecture and Ecosystem Layout
- [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md): Unified Subject-Transition Kernel and Docker-First Local Persistence
- [ADR-041](adr-041-mece-package-ontology-and-extension-modes.md): Target-State Package Ontology and Extension Modes
- [Package Metadata Policy](../../guides/reference/package-metadata-policy.md)
- [Tao](../../../system/tao.md)

---

||||||| a4a8a6a8c
---
<<<<<<< HEAD
---

## Background

The repository has accumulated too many thin top-level packages. Several of them carry only a small
slice of code and do not represent an independent ontology. That creates three recurring failures:

- repeated implementation of the same capability across packages
- repeated documentation explaining overlapping package boundaries
- weak front-loaded checks because package sprawl is treated as neutral instead of exceptional

This violates the repository Tao directly. `One Subject One Owner` and `Compaction by Default`
cannot hold if every reusable helper is allowed to become a new package root.

The repository also has a second package-shape failure: the package list contains both the
self-hosting repository system and the `di-effect` capability system, but older metadata flattened
them into one unlabeled axis. That made it too easy to confuse governance/build packages with
capability packages and too hard to identify temporary surface and adapter shells.

---

## Problem Statement

**Core Question**: What current-state package topology preserves full capability coverage while
minimizing top-level semantic entities, maximizing reuse, and making package convergence
machine-enforceable?

### First-Principles Requirements - Invariants

- **Ontology invariant**: a top-level package exists only when it owns a distinct semantic subject.
- **Owner invariant**: one semantic subject has one canonical top-level host.
- **Compaction invariant**: thin top-level shells must fold into a canonical host instead of
  persisting indefinitely.
- **Track invariant**: package metadata must distinguish shared substrate, repository self-hosting
  system, and `di-effect` capability packages.
- **Projection invariant**: publishability is not sufficient justification for a new package root.
- **Machine invariant**: topology decisions must live in a machine-readable SSOT, not only in prose.

### Non-Goals

- Creating a new umbrella package.
- Preserving every historical package as a long-lived first-class entity.
- Adding compatibility aliases as a permanent architecture layer.

---

## Constraints

- **Kernel alignment**: package ownership must align with `Tao + Subject + Transition + Chronicle`
  from [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md).
- **Ecosystem continuity**: [ADR-020](adr-020-enterprise-architecture.md) remains valid at the
  ecosystem-layer level, but its package panorama is narrowed by this ADR.
- **No semantic loss**: convergence may reduce package count and surface area, but not functional
  coverage or expressive power.
- **Migration realism**: packages marked `fold` may temporarily continue to exist during migration,
  but they are residue and not target-state truth.

---

## Decision

**Selected Approach**: Keep a small set of active hosts, mark thin packages as `fold` into those
hosts, mark non-cohesive residue buckets as `dissolve`, and move the live machine SSOT to a minimal
two-axis topology model: `track + role`.

The machine SSOT for this topology is
[`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml).

### Topology Contract

Each tracked package row declares:

- `track`: one of `shared`, `system`, `capability`
- `role`: one of `kernel`, `foundation`, `contracts`, `subject`, `surface`, `adapter`,
  `operations`, `proof`
- `disposition`: `keep`, `fold`, or `dissolve`
- `target`: required when `disposition = "fold"`
- `reason`: explicit convergence rationale

`keep` means the package is an active current-state host. It may be a target-state canonical host
or a temporary staging shell while a future shared host is being formed.

`fold` means the package is migration residue that converges into one active host.

`dissolve` means the package is residue that must disappear through redistribution rather than by
folding into one host.

### Active Host Rule

A package remains top-level only when it is an active host on the current physical surface. That
host may still be a staging shell, but it must be explicit.

---

## Active Hosts

The following packages remain active top-level hosts on the current physical surface:

| Track        | Role         | Package                   | Current meaning                                                              |
| ------------ | ------------ | ------------------------- | ---------------------------------------------------------------------------- |
| `shared`     | `kernel`     | `di-effect-core`          | semantic kernel and reusable primitives                                      |
| `shared`     | `foundation` | `di-effect-compat`        | compatibility boundary                                                       |
| `shared`     | `foundation` | `di-effect-stdlib`        | shared utility substrate                                                     |
| `shared`     | `contracts`  | `di-effect-contracts`     | provider-neutral declarations, schemas, manifests, and normalization         |
| `shared`     | `surface`    | `di-effect-surface`       | canonical shared invocation host                                             |
| `capability` | `subject`    | `di-effect-ai`            | agentic and model-integrated capability                                      |
| `capability` | `subject`    | `di-effect-data`          | data modeling and quality capability                                         |
| `capability` | `subject`    | `di-effect-observability` | metrics, tracing, and runtime observation                                    |
| `capability` | `subject`    | `di-effect-orchestration` | evented orchestration and workflow execution                                 |
| `capability` | `subject`    | `di-effect-security`      | security capability                                                          |
| `system`     | `subject`    | `di-effect-governance`    | repository self-hosting semantics: policy, chronicle, lineage, collaboration |
| `system`     | `operations` | `di-effect-tooling`       | automation, packaging, docsops, checks, and generation                       |
| `system`     | `surface`    | `di-effect-cli`           | canonical local human and agent surface for the repository system            |
| `shared`     | `adapter`    | `di-effect-db`            | current persistence-adapter staging host until `di-effect-adapters` exists   |
| `shared`     | `adapter`    | `di-effect-cloud`         | current cloud-adapter staging host until `di-effect-adapters` exists         |
| `shared`     | `proof`      | `di-effect-test`          | shared verification host                                                     |

---

## Fold And Dissolve Targets

The following packages are not independent roots and must converge into active hosts or dissolve:

| Package                   | Disposition | Target                    | Rationale                                                         |
| ------------------------- | ----------- | ------------------------- | ----------------------------------------------------------------- |
| `di-effect-async`         | `fold`      | `di-effect-core`          | async execution is shared kernel semantics                        |
| `di-effect-collections`   | `fold`      | `di-effect-stdlib`        | generic collections are utility substrate                         |
| `di-effect-fp`            | `fold`      | `di-effect-core`          | functional algebra is shared kernel semantics                     |
| `di-effect-serialization` | `fold`      | `di-effect-stdlib`        | serialization is utility substrate                                |
| `di-effect-system`        | `fold`      | `di-effect-stdlib`        | system helpers are utility substrate                              |
| `di-effect-text`          | `fold`      | `di-effect-stdlib`        | text helpers are utility substrate                                |
| `di-effect-validators`    | `fold`      | `di-effect-stdlib`        | validation helpers are utility substrate                          |
| `di-effect-dataeng`       | `fold`      | `di-effect-data`          | data engineering is one execution face of the data domain         |
| `di-effect-dataframe`     | `fold`      | `di-effect-data`          | dataframe adapters are one data-engineering slice                 |
| `di-effect-distributed`   | `fold`      | `di-effect-data`          | distributed execution is one data-engineering slice               |
| `di-effect-events`        | `fold`      | `di-effect-orchestration` | events are orchestration transitions                              |
| `di-effect-reactive`      | `fold`      | `di-effect-orchestration` | reactive coordination is orchestration                            |
| `di-effect-saga`          | `fold`      | `di-effect-orchestration` | saga semantics belong to orchestration                            |
| `di-effect-stream`        | `fold`      | `di-effect-orchestration` | streaming coordination belongs to orchestration                   |
| `di-effect-perf`          | `dissolve`  | none                      | caching/resilience/optimization residue must redistribute cleanly |

---

## Operational Consequences

### Required Checks

- Every package in `packages/` must have a topology row.
- Every topology row must declare exactly one `track` and one `role`.
- No `fold` target may point to a package that does not exist.
- Every `fold` target must exist and itself be `keep`.
- `dissolve` rows may not declare a single target.
- The canonical package remains `di-effect-core` and must be `shared`, `kernel`, and `keep`.

### Refactor Policy

- New reusable primitives default to existing active hosts.
- A new top-level package requires proof that no current active host owns the subject.
- Migration work should remove imports, docs, tests, and examples from folded or dissolved
  packages until they disappear as if they never existed.

---

## Rationale

### Why Not Keep Thin Packages

Packaging cost is not the same as semantic legitimacy. Thin packages increase local reasoning cost,
documentation volume, and dependency drift while providing little actual isolation.

### Why Not Use One Flat Package Axis

One flat position label cannot distinguish the repository's self-hosting system packages from the
`di-effect` capability packages. The correct move is a minimal two-axis model: `track + role`.

### Why Web/API Shells And Adapter Staging Hosts Stay Separate For Now

`di-effect-surface` now exists physically and owns the shared invocation kernel. `di-effect-api`
and `di-effect-web` therefore become fold-target shells around transport-specific concerns, while
`di-effect-cli` remains the canonical local surface for the repository system rather than a shared
surface root. `di-effect-db` and `di-effect-cloud` still remain current-state hosts only because
the shared `adapter` package does not yet exist physically.

### Why `di-effect-perf` Dissolves

`di-effect-perf` is not a stable package subject. It is a historical residue bucket spanning shared
substrate, observability, and provider adapters. Treating it as `keep` would preserve duplication.

---

## Impact Assessment

### Advantages

- Stronger SSOT/DRY enforcement at the package boundary.
- Clearer package ownership and easier reuse decisions during planning.
- Dual-track package meaning is now machine-readable instead of implied.
- Less duplicated prose across docs, READMEs, and examples.
- Smaller long-term maintenance surface without reducing capability coverage.

### Risks and Mitigations

| Risk                                 | Impact                     | Level  | Mitigation                                                                 |
| ------------------------------------ | -------------------------- | ------ | -------------------------------------------------------------------------- |
| migration spans multiple waves       | temporary dual surfaces    | Medium | mark fold/dissolve packages explicitly as residue and delete aggressively  |
| teams keep coding against residue    | repeated wheel reinvention | Medium | front-load policy checks and update examples/tests first                   |
| host packages become dumping grounds | degraded cohesion          | Medium | keep host boundaries tied to semantic subjects, not convenience            |
| staging hosts linger too long        | target-state drift         | Medium | keep ADR-041 as the target-state package ontology and delete staging hosts |

---

## Alternatives

| Option                                      | Assessment                                            | Conclusion  |
| ------------------------------------------- | ----------------------------------------------------- | ----------- |
| Keep current package panorama               | preserves fragmentation and duplicated semantics      | Not adopted |
| Add more package categories without folding | more taxonomy, same sprawl                            | Not adopted |
| Keep a single flat package-axis label       | hides the dual-track package reality                  | Not adopted |
| Collapse everything into one package        | destroys important capability and delivery boundaries | Not adopted |

---

## References

- [ADR-020](adr-020-enterprise-architecture.md): Enterprise Architecture and Ecosystem Layout
- [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md): Unified Subject-Transition Kernel and Docker-First Local Persistence
- [ADR-041](adr-041-mece-package-ontology-and-extension-modes.md): Target-State Package Ontology and Extension Modes
- [Package Metadata Policy](../../guides/reference/package-metadata-policy.md)
- [Tao](../../../system/tao.md)

---
||||||| cdf0a5b61
---

## Background

The repository has accumulated too many thin top-level packages. Several of them carry only a small
slice of code and do not represent an independent ontology. That creates three recurring failures:

- repeated implementation of the same capability across packages
- repeated documentation explaining overlapping package boundaries
- weak front-loaded checks because package sprawl is treated as neutral instead of exceptional

This violates the repository Tao directly. `One Subject One Owner` and `Compaction by Default`
cannot hold if every reusable helper is allowed to become a new package root.

The repository also has a second package-shape failure: the package list contains both the
self-hosting repository system and the `di-effect` capability system, but older metadata flattened
them into one unlabeled axis. That made it too easy to confuse governance/build packages with
capability packages and too hard to identify temporary surface and adapter shells.

---

## Problem Statement

**Core Question**: What current-state package topology preserves full capability coverage while
minimizing top-level semantic entities, maximizing reuse, and making package convergence
machine-enforceable?

### First-Principles Requirements - Invariants

- **Ontology invariant**: a top-level package exists only when it owns a distinct semantic subject.
- **Owner invariant**: one semantic subject has one canonical top-level host.
- **Compaction invariant**: thin top-level shells must fold into a canonical host instead of
  persisting indefinitely.
- **Track invariant**: package metadata must distinguish shared substrate, repository self-hosting
  system, and `di-effect` capability packages.
- **Projection invariant**: publishability is not sufficient justification for a new package root.
- **Machine invariant**: topology decisions must live in a machine-readable SSOT, not only in prose.

### Non-Goals

- Creating a new umbrella package.
- Preserving every historical package as a long-lived first-class entity.
- Adding compatibility aliases as a permanent architecture layer.

---

## Constraints

- **Kernel alignment**: package ownership must align with `Tao + Subject + Transition + Chronicle`
  from [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md).
- **Ecosystem continuity**: [ADR-020](adr-020-enterprise-architecture.md) remains valid at the
  ecosystem-layer level, but its package panorama is narrowed by this ADR.
- **No semantic loss**: convergence may reduce package count and surface area, but not functional
  coverage or expressive power.
- **Migration realism**: packages marked `fold` may temporarily continue to exist during migration,
  but they are residue and not target-state truth.

---

## Decision

**Selected Approach**: Keep a small set of active hosts, mark thin packages as `fold` into those
hosts, mark non-cohesive residue buckets as `dissolve`, and move the live machine SSOT to a minimal
two-axis topology model: `track + role`.

The machine SSOT for this topology is
[`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml).

### Topology Contract

Each tracked package row declares:

- `track`: one of `shared`, `system`, `capability`
- `role`: one of `kernel`, `foundation`, `contracts`, `subject`, `surface`, `adapter`,
  `operations`, `proof`
- `disposition`: `keep`, `fold`, or `dissolve`
- `target`: required when `disposition = "fold"`
- `reason`: explicit convergence rationale

`keep` means the package is an active current-state host. It may be a target-state canonical host
or a temporary staging shell while a future shared host is being formed.

`fold` means the package is migration residue that converges into one active host.

`dissolve` means the package is residue that must disappear through redistribution rather than by
folding into one host.

### Active Host Rule

A package remains top-level only when it is an active host on the current physical surface. That
host may still be a staging shell, but it must be explicit.

---

## Active Hosts

The following packages remain active top-level hosts on the current physical surface:

| Track        | Role         | Package                   | Current meaning                                                              |
| ------------ | ------------ | ------------------------- | ---------------------------------------------------------------------------- |
| `shared`     | `kernel`     | `di-effect-core`          | semantic kernel and reusable primitives                                      |
| `shared`     | `foundation` | `di-effect-compat`        | compatibility boundary                                                       |
| `shared`     | `foundation` | `di-effect-stdlib`        | shared utility substrate                                                     |
| `shared`     | `contracts`  | `di-effect-contracts`     | provider-neutral declarations, schemas, manifests, and normalization         |
| `shared`     | `surface`    | `di-effect-surface`       | canonical shared invocation host                                             |
| `capability` | `subject`    | `di-effect-ai`            | agentic and model-integrated capability                                      |
| `capability` | `subject`    | `di-effect-data`          | data modeling and quality capability                                         |
| `capability` | `subject`    | `di-effect-observability` | metrics, tracing, and runtime observation                                    |
| `capability` | `subject`    | `di-effect-orchestration` | evented orchestration and workflow execution                                 |
| `capability` | `subject`    | `di-effect-security`      | security capability                                                          |
| `system`     | `subject`    | `di-effect-governance`    | repository self-hosting semantics: policy, chronicle, lineage, collaboration |
| `system`     | `operations` | `di-effect-tooling`       | automation, packaging, docsops, checks, and generation                       |
| `system`     | `surface`    | `di-effect-cli`           | canonical local human and agent surface for the repository system            |
| `shared`     | `adapter`    | `di-effect-db`            | current persistence-adapter staging host until `di-effect-adapters` exists   |
| `shared`     | `adapter`    | `di-effect-cloud`         | current cloud-adapter staging host until `di-effect-adapters` exists         |
| `shared`     | `proof`      | `di-effect-test`          | shared verification host                                                     |

---

## Fold And Dissolve Targets

The following packages are not independent roots and must converge into active hosts or dissolve:

| Package                   | Disposition | Target                    | Rationale                                                         |
| ------------------------- | ----------- | ------------------------- | ----------------------------------------------------------------- |
| `di-effect-async`         | `fold`      | `di-effect-core`          | async execution is shared kernel semantics                        |
| `di-effect-collections`   | `fold`      | `di-effect-stdlib`        | generic collections are utility substrate                         |
| `di-effect-fp`            | `fold`      | `di-effect-core`          | functional algebra is shared kernel semantics                     |
| `di-effect-serialization` | `fold`      | `di-effect-stdlib`        | serialization is utility substrate                                |
| `di-effect-system`        | `fold`      | `di-effect-stdlib`        | system helpers are utility substrate                              |
| `di-effect-text`          | `fold`      | `di-effect-stdlib`        | text helpers are utility substrate                                |
| `di-effect-validators`    | `fold`      | `di-effect-stdlib`        | validation helpers are utility substrate                          |
| `di-effect-dataeng`       | `fold`      | `di-effect-data`          | data engineering is one execution face of the data domain         |
| `di-effect-dataframe`     | `fold`      | `di-effect-data`          | dataframe adapters are one data-engineering slice                 |
| `di-effect-distributed`   | `fold`      | `di-effect-data`          | distributed execution is one data-engineering slice               |
| `di-effect-events`        | `fold`      | `di-effect-orchestration` | events are orchestration transitions                              |
| `di-effect-reactive`      | `fold`      | `di-effect-orchestration` | reactive coordination is orchestration                            |
| `di-effect-saga`          | `fold`      | `di-effect-orchestration` | saga semantics belong to orchestration                            |
| `di-effect-stream`        | `fold`      | `di-effect-orchestration` | streaming coordination belongs to orchestration                   |
| `di-effect-perf`          | `dissolve`  | none                      | caching/resilience/optimization residue must redistribute cleanly |

---

## Operational Consequences

### Required Checks

- Every package in `packages/` must have a topology row.
- Every topology row must declare exactly one `track` and one `role`.
- No `fold` target may point to a package that does not exist.
- Every `fold` target must exist and itself be `keep`.
- `dissolve` rows may not declare a single target.
- The canonical package remains `di-effect-core` and must be `shared`, `kernel`, and `keep`.

### Refactor Policy

- New reusable primitives default to existing active hosts.
- A new top-level package requires proof that no current active host owns the subject.
- Migration work should remove imports, docs, tests, and examples from folded or dissolved
  packages until they disappear as if they never existed.

---

## Rationale

### Why Not Keep Thin Packages

Packaging cost is not the same as semantic legitimacy. Thin packages increase local reasoning cost,
documentation volume, and dependency drift while providing little actual isolation.

### Why Not Use One Flat Package Axis

One flat position label cannot distinguish the repository's self-hosting system packages from the
`di-effect` capability packages. The correct move is a minimal two-axis model: `track + role`.

### Why Web/API Shells And Adapter Staging Hosts Stay Separate For Now

`di-effect-surface` now exists physically and owns the shared invocation kernel. `di-effect-api`
and `di-effect-web` therefore become fold-target shells around transport-specific concerns, while
`di-effect-cli` remains the canonical local surface for the repository system rather than a shared
surface root. `di-effect-db` and `di-effect-cloud` still remain current-state hosts only because
the shared `adapter` package does not yet exist physically.

### Why `di-effect-perf` Dissolves

`di-effect-perf` is not a stable package subject. It is a historical residue bucket spanning shared
substrate, observability, and provider adapters. Treating it as `keep` would preserve duplication.

---

## Impact Assessment

### Advantages

- Stronger SSOT/DRY enforcement at the package boundary.
- Clearer package ownership and easier reuse decisions during planning.
- Dual-track package meaning is now machine-readable instead of implied.
- Less duplicated prose across docs, READMEs, and examples.
- Smaller long-term maintenance surface without reducing capability coverage.

### Risks and Mitigations

| Risk                                 | Impact                     | Level  | Mitigation                                                                 |
| ------------------------------------ | -------------------------- | ------ | -------------------------------------------------------------------------- |
| migration spans multiple waves       | temporary dual surfaces    | Medium | mark fold/dissolve packages explicitly as residue and delete aggressively  |
| teams keep coding against residue    | repeated wheel reinvention | Medium | front-load policy checks and update examples/tests first                   |
| host packages become dumping grounds | degraded cohesion          | Medium | keep host boundaries tied to semantic subjects, not convenience            |
| staging hosts linger too long        | target-state drift         | Medium | keep ADR-041 as the target-state package ontology and delete staging hosts |

---

## Alternatives

| Option                                      | Assessment                                            | Conclusion  |
| ------------------------------------------- | ----------------------------------------------------- | ----------- |
| Keep current package panorama               | preserves fragmentation and duplicated semantics      | Not adopted |
| Add more package categories without folding | more taxonomy, same sprawl                            | Not adopted |
| Keep a single flat package-axis label       | hides the dual-track package reality                  | Not adopted |
| Collapse everything into one package        | destroys important capability and delivery boundaries | Not adopted |

---

## References

- [ADR-020](adr-020-enterprise-architecture.md): Enterprise Architecture and Ecosystem Layout
- [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md): Unified Subject-Transition Kernel and Docker-First Local Persistence
- [ADR-041](adr-041-mece-package-ontology-and-extension-modes.md): Target-State Package Ontology and Extension Modes
- [Package Metadata Policy](../../guides/reference/package-metadata-policy.md)
- [Tao](../../../system/tao.md)

---
>>>>>>> dev

---
>>>>>>> dev
---
## Version History

| Version | Date       | Change                                                                              |
| ------- | ---------- | ----------------------------------------------------------------------------------- |
| 1.0     | 2026-04-11 | Initial package topology and canonical host convergence decision                    |
| 1.1     | 2026-04-11 | Replace flat position labels with `track + role`; mark perf as dissolution residue  |
| 1.2     | 2026-04-11 | Add `di-effect-contracts` as an active shared contracts host on the current surface |
