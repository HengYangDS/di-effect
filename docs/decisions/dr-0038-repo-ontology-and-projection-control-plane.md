---
subject: di-effect:decision:repo-ontology-and-projection-control-plane
role: decision
state: canonical
decision_id: DR-0038
decision_status: superseded
date: 2026-03-26
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  superseded_by: DR-0049
  formerly: ADR-038
  restored_from: 3bdc6e80e:docs/decisions/adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md
---

# DR-0038: Repo Ontology and Projection Control Plane

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Decision Version**: 1.0
- **Scope**: [di-effect](../../README.md) / Global / Repository Architecture
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](README.md)

> **Boundary Statement**: This ADR defines repo-wide ontology and control-plane semantics; the
> accepted [`di-effect-core`](../../packages/di-effect-core/README.md) Layer 0-4 semantic
> model in [ADR-002](dr-0002-effect-five-layer.md) remains unchanged.
>
> **Ops Note**: DocOS != RepoOS. `docs/_meta/` remains the documentation-domain
> control plane, while repo-wide ontology inputs live under
> `.config/tooling/repo/meta/`.
>
> **Usage**: Start from the invariants here before using package layout, generated models, or proof
> lanes as architecture truth.

---

## Table of Contents

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)
- [References](#references)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

The repository has grown beyond a package-only or docs-only architecture model. Live capability
truth sits in OpenSpec, documentation already has a dedicated control plane, resources already use
logical identifiers, and runtime proof already spans Docker-first drills, tests, and generated
evidence. At the same time, repo-wide terminology still over-relies on package tiers and folder
names.

That mismatch creates drift. `layer` language is reused at incompatible scales, packages become
architecture owners by accident,
`di-effect-tooling` accumulates unrelated
responsibilities, and surfaces such as [`tests/`](../../tests),
[`examples/`](../../examples), command-plane entries, and [`tools/`](../../tools) are
treated as secondary even when they are primary in runtime behavior and proof.

---

## Problem Statement

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

**Core Question**: What is the minimal repo-wide architecture model that preserves canonical
ownership under dynamic reorganization while maximizing reuse, locality, and proofability?

### First-Principles Requirements: Invariants

- **Identity invariant**: asset identity is typed and path-independent.
- **Ownership invariant**: one invariant has one canonical owner.
- **Projection invariant**: generated views never become canonical truth.

### Functional Requirements

- **Stable planes**: the full repository must classify assets through a repo-wide plane model that
  remains valid under future package or tooling reshapes.
- **Vocabulary discipline**: `layer` must remain reserved for the accepted core semantic layers;
  repo-wide structure needs a different vocabulary.
- **Surface completeness**: packages, docs, rules, skills, tests, examples, scripts, tools,
  resources, and `var/` must all have first-class roles.
- **Control-plane separation**: docs governance, repo ontology, change truth, and runtime proof must
  stay explicitly separate.
- **Dynamic extensibility**: destructive package changes must be possible without redefining the
  architecture from raw paths each time.

### Assumptions

- The repository remains a multi-surface monorepo with long-lived automation and agent consumers.
- Package boundaries may be redefined aggressively in future waves.
- Machine-readable control inputs are required for validation, generation, and agent execution.

### Non-Goals

- Redefining the core semantic layers in [ADR-002](dr-0002-effect-five-layer.md).
- Introducing one giant central architecture graph file as the sole truth surface.
- Performing the full package split or validator migration in the same ADR.

---

## Constraints

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- **Compatibility**: Repository compatibility and CI matrix remain governed by existing SSOT and
  packaging policy.
- **OpenSpec authority**: Live behavioral truth remains the capability-local pattern
  `openspec/specs/<capability>/spec.md`; see [OpenSpec specs](../../openspec/specs/README.md).
- **DocOS authority**: Documentation-domain governance remains in `docs/_meta/`
  and the DocOS adoption contract.
- **Repo layout**: No new top-level directories are introduced; repo-wide ontology inputs must fit
  inside existing governance surfaces.
- **Locality**: Capability-local or domain-local truth must stay close to its natural owner and be
  compiled into projections rather than centralized by cosmetic path cleanup.

---

## Decision

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

**Selected Approach**: Adopt a repo-wide ontology and projection control-plane model based on five
planes: `Truth`, `Rule`, `Realization`, `Proof`, and `State`.

### Key Properties Coverage

| Invariant            | How the design guarantees it                                                             |
| -------------------- | ---------------------------------------------------------------------------------------- |
| Identity invariant   | typed asset IDs and asset kinds replace raw paths as identity                            |
| Ownership invariant  | one invariant, one owner, many derived projections                                       |
| Projection invariant | generated views, renderings, and catalogs are rebuildable outputs, not canonical sources |

### Key Object Mapping: SSOT

| Plane       | Canonical objects                                                   | Typical roots                                                                                                                                                                               |
| ----------- | ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Truth       | Capability, Decision                                                | [`openspec/specs/`](../../openspec/specs/README.md), `docs/decisions/adr/accepted/`, `docs/decisions/dec/accepted/`                                                                         |
| Rule        | Policy, AssetKind, RelationType, SurfaceRole                        | `.config/tooling/repo/meta/`, `rules/`, domain-local control planes such as `docs/_meta/`                                                                                                   |
| Realization | Assembly, Module, Narrative, Action, EnvironmentShell, ResourcePack | [`packages/`](../../packages), [`docs/`](../README.md), `skills/`, [`examples/`](../../examples), command-plane entries, [`tools/`](../../tools), [`resources/`](../../resources/README.md) |
| Proof       | ProofSet, gate, drill, report contract                              | [`tests/`](../../tests), `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks`, retained drill contracts                                                                    |
| State       | StateStream                                                         | `var/`                                                                                                                                                                                      |

**Notes**:

- `layer` is reserved for the accepted core semantic layers from
  [ADR-002](dr-0002-effect-five-layer.md).
- Paths remain storage coordinates, not canonical identity.
- Packages are realization surfaces, not the global architecture ontology.
- DocOS != RepoOS; docs governance stays local while repo-wide ontology remains distinct.

---

## Rationale

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

### Package-First Repository Model

- **Strengths**: simple when the repo is mostly code packages.
- **Constraints**: collapses proof, runtime, docs, resource, and action surfaces into auxiliary
  residue once the repository grows beyond packages.

### Docs-Only Control Plane

- **Strengths**: works for documentation governance and portal generation.
- **Constraints**: cannot legitimately own package, proof, runtime, or state semantics without
  overextending the docs domain.

### Repo Ontology + Projection Control Plane: Selected

- **Strengths**: preserves locality, keeps truth surfaces explicit, allows dynamic package
  reshaping, and gives every top-level surface a stable role.
- **Constraints**: requires a new vocabulary and staged validator migration.

---

## Impact Assessment

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

### Advantages

- **Semantic clarity**: repository vocabulary becomes MECE across truth, rules, realizations,
  proofs, and state.
- **Safer restructuring**: packages and folders can move without redefining architecture truth from
  scratch.
- **Better reuse**: RepoOS can compile projections for docs, modeling, proof planning, and runtime
  checks from the same canonical inputs.
- **Aesthetic consistency**: the model follows first principles instead of historical path
  accidents.

### Risks and Mitigations

| Risk                                                     | Impact                                      | Level  | Mitigation                                                                              |
| -------------------------------------------------------- | ------------------------------------------- | ------ | --------------------------------------------------------------------------------------- |
| Terminology migration is partial for a while             | mixed language across docs and policy       | Medium | freeze the vocabulary in ADR/OpenSpec first, then migrate policy and guides in waves    |
| Repo meta plane is confused with DocOS                   | duplicated or conflicting metadata          | Medium | make DocOS != RepoOS explicit and keep domain-specific control planes local             |
| `di-effect-tooling` remains overloaded during transition | continued conceptual drift                  | Medium | declare the target RepoOS slices and migrate by wave rather than by ad hoc accumulation |
| Validators lag the new design                            | temporary gap between truth and enforcement | Medium | land canonical inputs first and migrate validators as follow-on implementation work     |

### Cost and Scope

- **Development cost**: moderate, because the first batch is mostly design and control-plane
  scaffolding.
- **Maintenance cost**: lower than the current package-tier drift once validators and projections
  share one ontology.
- **Impact scope**: OpenSpec capability topology, repo policy, docs and blueprint surfaces, repo
  tooling, and future package restructuring waves.

---

## Alternatives

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

| Option                                           | Assessment                                                         | Conclusion  |
| ------------------------------------------------ | ------------------------------------------------------------------ | ----------- |
| Keep package tiers as repo-wide truth            | simple but semantically wrong for proofs, tools, docs, and runtime | Not adopted |
| Centralize all repo metadata under `docs/_meta/` | overextends docs governance into non-doc domains                   | Not adopted |
| One giant central graph file as canonical truth  | destroys locality and becomes a drift hotspot                      | Not adopted |

---

## References

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- [ADR-002](dr-0002-effect-five-layer.md): Five-Layer Effect Architecture
- [ADR-020](dr-0020-enterprise-architecture.md): Enterprise Architecture and Ecosystem Layout
- **Documentation Operating Model**:
  `documentation-operating-model.md`
- **Documentation System Adoption**:
  `documentation-system-adoption.md`
- **Resources**: [`resources/README.md`](../../resources/README.md)

---

## Decision Change Ledger

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

| Version | Date       | Change Class | Authority Delta                                                  | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | ---------------------------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 1.0     | 2026-03-26 | Accepted     | Initial repo-wide ontology and projection control-plane decision | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |
