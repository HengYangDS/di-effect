---
id: ADR-040-package-topology-and-canonical-host-convergence
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-04-11
decision_version: 1.4
decision_changed: 2026-05-12
record_reviewed: 2026-05-13
summary: Package Topology and Canonical Host Convergence
supersedes:
superseded_by:
links:
---

# ADR-040: Package Topology and Canonical Host Convergence

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-04-11
- **Decision Version**: 1.4
- **Decision Change Date**: 2026-05-12
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect](../../../../README.md) / Global / Package Topology
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the current physical package topology and the machine
> SSOT that keeps it converged. [ADR-041](adr-041-mece-package-ontology-and-extension-modes.md)
> defines the deeper target ontology and extension modes.
> [ADR-020](adr-020-enterprise-architecture.md) remains the ecosystem backdrop;
> [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md) remains
> the repo-kernel constraint.

---

## Background

The repository previously accumulated thin top-level packages and staging shells that did not own
independent semantic subjects. That created repeated implementation, repeated documentation, weak
front-loaded checks, and ambiguous package ownership.

The repository now has a narrower physical package set. The convergence mechanism must preserve that
state in machine-readable form so package sprawl cannot return through publishability, temporary
staging names, or compatibility aliases.

---

## Problem Statement

**Core Question**: What current-state package topology preserves full capability coverage while
minimizing top-level semantic entities, maximizing reuse, and making package convergence
machine-enforceable?

### First-Principles Requirements - Invariants

- **Ontology invariant**: a top-level package exists only when it owns a distinct semantic subject
  or shared shell role.
- **Owner invariant**: one semantic subject has one canonical top-level host.
- **Compaction invariant**: thin top-level shells fold into canonical hosts or disappear.
- **Track invariant**: package metadata distinguishes shared substrate, repository self-hosting
  system packages, and `di-effect` capability packages.
- **Projection invariant**: publishability is not sufficient justification for a package root.
- **Machine invariant**: topology decisions live in machine-readable policy, not only in prose.

---

## Constraints

- **Kernel alignment**: package ownership must align with `Tao + Subject + Transition + Chronicle`
  from [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md).
- **Ecosystem continuity**: [ADR-020](adr-020-enterprise-architecture.md) remains valid at the
  ecosystem level, but its package panorama is narrowed by this ADR.
- **No semantic loss**: convergence may reduce package count and surface area, but not functional
  coverage or expressive power.
- **No compatibility residue**: removed package names must not re-enter as alias packages,
  forwarding shells, or caller-preservation shields.
- **Machine SSOT**: the active package topology is
  [`.config/tooling/repo/package_metadata.toml`][config-package-metadata-config].

---

## Decision

**Selected Approach**: Keep only active canonical package hosts in the live topology policy. Retired
thin packages, staging adapter shells, and dissolved residue packages are no longer current-state
package rows.

### Topology Contract

Each tracked package row declares:

- `track`: one of `shared`, `system`, `capability`
- `role`: one of `kernel`, `utility`, `contracts`, `subject`, `surface`, `adapter`, `operations`,
  `proof`
- `disposition`: `keep`
- `reason`: explicit ownership rationale

The live policy may continue to support `fold` and `dissolve` validation semantics for migration
work, but the current accepted package surface contains only `keep` rows.

### Active Hosts

The following packages are the active top-level hosts on the current physical surface:

| Track        | Role         | Package                   | Current meaning                                                              |
| ------------ | ------------ | ------------------------- | ---------------------------------------------------------------------------- |
| `shared`     | `kernel`     | `di-effect-core`          | semantic kernel and canonical shared primitives                              |
| `shared`     | `utility`    | `di-effect-stdlib`        | shared utility substrate                                                     |
| `shared`     | `contracts`  | `di-effect-contracts`     | provider-neutral declarations, schemas, manifests, and event envelopes       |
| `shared`     | `surface`    | `di-effect-surface`       | shared invocation context, protocol transport, and interaction contracts     |
| `shared`     | `adapter`    | `di-effect-adapters`      | provider-specific backend bindings and optional integration shells           |
| `shared`     | `proof`      | `di-effect-test`          | shared verification helpers and fixtures                                     |
| `system`     | `subject`    | `di-effect-governance`    | repository self-hosting semantics: policy, chronicle, lineage, collaboration |
| `system`     | `surface`    | `di-effect-cli`           | canonical local human and agent surface for the repository system            |
| `system`     | `operations` | `di-effect-tooling`       | automation, packaging, docsops, checks, and generation                       |
| `capability` | `subject`    | `di-effect-ai`            | agentic and model-integrated capability                                      |
| `capability` | `subject`    | `di-effect-data`          | data modeling, dataframe IO, lakehouse adapters, and quality                 |
| `capability` | `subject`    | `di-effect-observability` | metrics, tracing, and runtime observation                                    |
| `capability` | `subject`    | `di-effect-orchestration` | event replay, workflow execution, and orchestration                          |
| `capability` | `subject`    | `di-effect-security`      | security controls and crypto integrations                                    |

### Retired Residue

The historical package names below are not active topology entities:

- thin utility and functional shells such as `di-effect-async`, `di-effect-collections`,
  `di-effect-fp`, `di-effect-serialization`, `di-effect-system`, `di-effect-text`, and
  `di-effect-validators`
- data execution projections such as `di-effect-dataeng`, `di-effect-dataframe`, and
  `di-effect-distributed`
- orchestration projections such as `di-effect-events`, `di-effect-reactive`, `di-effect-saga`, and
  `di-effect-stream`
- staging adapter or surface shells such as `di-effect-db`, `di-effect-cloud`, `di-effect-api`, and
  `di-effect-web`
- the dissolved performance residue package `di-effect-perf`

Their retained substance belongs inside the active hosts above, with target-state ontology refined
by [ADR-041](adr-041-mece-package-ontology-and-extension-modes.md).

---

## Operational Consequences

### Required Checks

- Every physical package in `packages/` must have exactly one topology row.
- No topology row may point at a package that does not exist.
- The canonical package remains `di-effect-core` and must be `shared`, `kernel`, and `keep`.
- New reusable primitives default to existing active hosts.
- A new top-level package requires proof that no current host owns the subject.

### Refactor Policy

- Remove imports, docs, tests, examples, and generated projections that preserve retired package
  names as active authority.
- Do not add package alias shells, forwarding packages, or `retired_*` / `deprecated_*` wrappers.
- Route provider-specific code through `di-effect-adapters`; route shared invocation concerns
  through `di-effect-surface`; route declarative contracts through `di-effect-contracts`.

---

## Rationale

### Why Not Keep Thin Packages

Packaging cost is not semantic legitimacy. Thin packages increase local reasoning cost,
documentation volume, and dependency drift while providing little actual isolation.

### Why The Machine SSOT Is Mandatory

Prose alone can misstate the package array. The policy file gives validators, generators, and agents
the same concrete topology facts: package name, track, role, disposition, and rationale.

### Why `di-effect-adapters` And `di-effect-surface` Are Active Hosts

Provider churn and invocation protocols are real shared shells. Keeping them explicit prevents
capability packages from absorbing vendor clients or user-entrypoint mechanics as incidental code.

### Why Retired Names Must Stay Retired

Reintroducing retired package names as compatibility shells would recreate the ambiguity this ADR
removed. Compatibility belongs only inside the approved portability boundary, not in new package
surfaces.

---

## Impact Assessment

### Advantages

- Stronger SSOT/DRY enforcement at the package boundary.
- Clearer package ownership and easier reuse decisions during planning.
- Track, role, and disposition package meaning is machine-readable instead of implied.
- Less duplicated prose across docs, READMEs, and examples.
- Smaller long-term maintenance surface without reducing capability coverage.

### Risks and Mitigations

| Risk                                 | Impact                     | Level  | Mitigation                                                          |
| ------------------------------------ | -------------------------- | ------ | ------------------------------------------------------------------- |
| teams code against retired names     | repeated wheel reinvention | Medium | front-load package metadata and import-boundary checks              |
| active hosts become dumping grounds  | degraded cohesion          | Medium | keep host boundaries tied to semantic subjects and ADR-041 ontology |
| package metadata drifts from reality | false architecture truth   | Medium | require package metadata sync and topology consistency checks       |

---

## Alternatives

| Option                                      | Assessment                                            | Conclusion  |
| ------------------------------------------- | ----------------------------------------------------- | ----------- |
| Keep current package panorama               | preserves fragmentation and duplicated semantics      | Not adopted |
| Add more package categories without folding | more taxonomy, same sprawl                            | Not adopted |
| Keep a single flat package-axis label       | hides the track/role/disposition package reality      | Not adopted |
| Collapse everything into one package        | destroys important capability and delivery boundaries | Not adopted |

---

## References

- [ADR-020](adr-020-enterprise-architecture.md): Enterprise Architecture and Ecosystem Layout
- [ADR-039][adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence]: Unified
  Subject-Transition Kernel and Docker-First Local Persistence
- [ADR-041](adr-041-mece-package-ontology-and-extension-modes.md): Target-State Package Ontology and
  Extension Modes
- [Package Metadata Policy](../../../guides/reference/package-metadata-policy.md)
- [Tao](../../../../system/tao.md)

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                    | Impact                                                             | Evidence                                                                      |
| ------- | ---------- | ------------ | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| 1.4     | 2026-05-12 | Amended      | Replace obsolete package-axis wording with track/role/disposition topology terms   | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Operational Consequences](#operational-consequences) |
| 1.3     | 2026-05-12 | Clarified    | Restore full ADR text and align active hosts with package metadata policy v3       | Narrows interpretation without expanding decision authority.       | frontmatter + [Decision Change Ledger](#decision-change-ledger)               |
| 1.2     | 2026-04-11 | Amended      | Add `di-effect-contracts` as an active shared contracts host                       | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Operational Consequences](#operational-consequences) |
| 1.1     | 2026-04-11 | Amended      | Replace flat position labels with `track + role`; mark perf as dissolution residue | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                               |
| 1.0     | 2026-04-11 | Accepted     | Initial package topology and canonical host convergence decision                   | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)               |

[adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence]: adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
[config-package-metadata-config]: ../../../../.config/tooling/repo/package_metadata.toml
