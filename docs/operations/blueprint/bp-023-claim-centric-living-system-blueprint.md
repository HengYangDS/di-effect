# Subject-Transition Kernel Blueprint

- **Status**: Active
- **Last Updated**: 2026-04-10

## Purpose

Define the minimal repository kernel that can generate the rest of the operating system without
introducing a second semantic center.

Historical filename residue remains during migration, but the active design now centers on the
subject-transition kernel. The active kernel is:
<<<<<<< HEAD
||||||| cdf0a5b61
This blueprint exists for session durability, authority continuity, and execution recovery. It
defines the semantic kernel, bounded-context collaboration model, and destructive migration route
that compresses the current distributed governance surfaces into one claim-centric system.
=======

`Tao + Subject + Transition + Chronicle`

This blueprint is the semantic compression layer that binds RepoOS, DocOS, OpenSpec, local
collaboration, Docker-first runtime, and evolution feedback into one readable kernel grammar.
>>>>>>> dev

`Tao + Subject + Transition + Chronicle`

<<<<<<< HEAD
This blueprint is the semantic compression layer that binds RepoOS, DocOS, OpenSpec, local
collaboration, Docker-first runtime, and evolution feedback into one readable kernel grammar.
||||||| cdf0a5b61
## Scope
=======
## Kernel Compression
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
In scope:
=======
### Tao
>>>>>>> dev

<<<<<<< HEAD
## Kernel Compression
||||||| cdf0a5b61
1. The final semantic kernel for repository truth, proof, projection, exception, and transition
   handling.
1. The token-aware collaboration model for one human, many humans, one agent, and many agents.
1. The destructive migration route from the current repository state to the target living system.
1. The acceptance criteria, thought experiments, and telemetry required to prove the target system
   works.
=======
The objective function:
>>>>>>> dev

<<<<<<< HEAD
### Tao
||||||| cdf0a5b61
Out of scope:
=======
1. entropy must not increase,
1. required context must not increase,
1. repeated late failures must move left, and
1. repeated parallel expression must compact.
>>>>>>> dev

<<<<<<< HEAD
The objective function:
||||||| cdf0a5b61
1. Immediate deletion of existing owner truths such as
   [`openspec/specs/`](../../../openspec/specs/README.md),
   [`docs/adr/accepted/`](../../adr/accepted/), or [`docs/dec/accepted/`](../../dec/accepted/).
1. Replacing local owner semantics with a giant central metadata dump.
1. Treating generated capsules, generated graphs, or generated indexes as canonical truth.
=======
### Subject

The governed semantic object.

Examples in this repository include:

- one OpenSpec capability,
- one shared runtime contract,
- one package-owned primitive,
- one document topic owner,
- one collaboration contract,
- one policy registry.

One subject has one canonical owner surface.

### Transition

The judged movement over one or more subjects.

A valid transition must:

1. resolve the subject first,
1. declare `reuse`, `extend`, `extract`, or `new`,
1. mutate the owner surface instead of shadow copies,
1. prove the intended closure, and
1. emit enough inscriptions for replay and review.

### Chronicle

The only execution truth stream.

Chronicle records what actually happened, with timestamps, proof ids, principle ids, subject refs,
inscription refs, and escape signals. Reports, ledgers, dashboards, and generated views are all
projections of Chronicle or of canonical owner surfaces.
>>>>>>> dev

1. entropy must not increase,
1. required context must not increase,
1. repeated late failures must move left, and
1. repeated parallel expression must compact.

<<<<<<< HEAD
### Subject
||||||| cdf0a5b61
## Final Axioms
=======
## Kernel Constitution
>>>>>>> dev

<<<<<<< HEAD
The governed semantic object.
||||||| cdf0a5b61
1. Verified truth with minimum authority and bounded context.
1. One verified claim, one canonical owner, one executable proof chain.
1. Paths are addresses, not identity.
1. Generated views are disposable and must be regenerated from canonical sources.
1. Exceptions are explicit, bounded, owned, and expiring.
1. Accepted transitions must not increase kernel entropy or required context.
=======
### One Subject One Owner
>>>>>>> dev

<<<<<<< HEAD
Examples in this repository include:
||||||| cdf0a5b61
Compressed form:
=======
No semantic object may have parallel active owners.
>>>>>>> dev

<<<<<<< HEAD
- one OpenSpec capability,
- one shared runtime contract,
- one package-owned primitive,
- one document topic owner,
- one collaboration contract,
- one policy registry.
||||||| cdf0a5b61
```text
Repository = Local Truth + Claim Graph + Resolver + Proof Closure + Projection Pipeline + Evolve Loop
```
=======
### Resolve Before Create
>>>>>>> dev

<<<<<<< HEAD
One subject has one canonical owner surface.
||||||| cdf0a5b61
Optimization target:
=======
A new package helper, policy file, document, or workflow surface may not be created until the
subject owner is resolved.
>>>>>>> dev

<<<<<<< HEAD
### Transition
||||||| cdf0a5b61
```text
Minimize H_kernel
Minimize T_required
```
=======
### Mandatory Reuse Decision
>>>>>>> dev

<<<<<<< HEAD
The judged movement over one or more subjects.
||||||| cdf0a5b61
Where:
=======
Every governed transition must declare whether it is reusing, extending, extracting, or creating.
This is not a review-time inference.
>>>>>>> dev

<<<<<<< HEAD
A valid transition must:
||||||| cdf0a5b61
- `H_kernel` = duplicate authority + unresolved claims + overlapping ownership + unbounded
  exceptions + unproven normative change + semantically independent hand-maintained projections
- `T_required` = minimum context tokens required for a human or agent to act safely
=======
### Projection Is Disposable
>>>>>>> dev

<<<<<<< HEAD
1. resolve the subject first,
1. declare `reuse`, `extend`, `extract`, or `new`,
1. mutate the owner surface instead of shadow copies,
1. prove the intended closure, and
1. emit enough inscriptions for replay and review.
||||||| cdf0a5b61
For every accepted transition:
=======
GitLab, dashboards, generated indexes, JSON exports, and render products are projection planes.
They may aid collaboration, but they do not own truth.
>>>>>>> dev

<<<<<<< HEAD
### Chronicle
||||||| cdf0a5b61
```text
Delta(H_kernel) <= 0
Delta(T_required) <= 0
```
=======
### Worktree Parallelism

Tracked local parallel execution happens in `task/*` worktrees. Parallelism comes from isolated
mutation slices, not from fixed seats.

### Docker-First Local Persistence

If a local service is canonical to repo-owned runtime operation, it runs in Docker and persists
under `var/tools/<stack>/`.

### Chronicle Wins

When a bootstrap or projection surface disagrees with Chronicle, Chronicle wins and the other
surface is residue.
>>>>>>> dev

The only execution truth stream.

<<<<<<< HEAD
Chronicle records what actually happened, with timestamps, proof ids, principle ids, subject refs,
inscription refs, and escape signals. Reports, ledgers, dashboards, and generated views are all
projections of Chronicle or of canonical owner surfaces.
||||||| cdf0a5b61
## Kernel Laws
=======
## Planes Derived From The Kernel
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
### Stable Claim Law
=======
| Plane           | Meaning                                       | Canonical examples                                                        |
| --------------- | --------------------------------------------- | ------------------------------------------------------------------------- |
| `tao`           | source judgment, constitution, and invariants | `system/tao.md`                                                           |
| `owner`         | canonical subject surfaces                    | `openspec/specs/`, `docs/adr/`, `docs/dec/`, selected `.config/**`        |
| `transition`    | governed change and proof execution           | OpenSpec changes, policy runs, worktree-bounded edits, Temporal execution |
| `chronicle`     | judged execution facts                        | `var/system/chronicle.jsonl`                                              |
| `projection`    | disposable views and remote mirrors           | GitLab, generated docs, dashboards, reports                               |
| `compatibility` | bounded migration residue                     | archived bootstrap-registry snapshot, `YouTrack`, fixed-seat language     |
>>>>>>> dev

<<<<<<< HEAD
## Kernel Constitution

### One Subject One Owner

No semantic object may have parallel active owners.

### Resolve Before Create

A new package helper, policy file, document, or workflow surface may not be created until the
subject owner is resolved.

### Mandatory Reuse Decision

Every governed transition must declare whether it is reusing, extending, extracting, or creating.
This is not a review-time inference.

### Projection Is Disposable

GitLab, dashboards, generated indexes, JSON exports, and render products are projection planes.
They may aid collaboration, but they do not own truth.

### Worktree Parallelism

Tracked local parallel execution happens in `task/*` worktrees. Parallelism comes from isolated
mutation slices, not from fixed seats.

### Docker-First Local Persistence

If a local service is canonical to repo-owned runtime operation, it runs in Docker and persists
under `var/tools/<stack>/`.
||||||| cdf0a5b61
Every normative claim has a stable identifier independent of path, tool, host, and executor.

### Single Authority Law

Every claim has exactly one canonical owner.

### Proof Closure Law

Every claim has at least one executable proof closure.

### Derived-Only Law

Anything not designated as canonical authority is realization, proof, projection, or runtime state
only.

### Context Economy Law

No actor may load more context than the minimum closure required for safe action.

### Exception Sunset Law

Every exception is explicit, bounded, owned, justified, and expiring.

### Non-Drift Law

No accepted transition may increase unresolved authority, duplicate semantics, or required context.
=======
`Constitution`, `Method`, `Use`, and `Evidence` are working grammar inside these planes, not extra
planes.
>>>>>>> dev

### Chronicle Wins

<<<<<<< HEAD
When a bootstrap or projection surface disagrees with Chronicle, Chronicle wins and the other
surface is residue.
||||||| cdf0a5b61
## Kernel Types
=======
## Full Tao System
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
The kernel needs only these semantic types:
=======
The Tao system is not an extra subsystem beside RepoOS, DocOS, OpenSpec, or `di-effect`.
>>>>>>> dev

<<<<<<< HEAD
## Planes Derived From The Kernel
||||||| cdf0a5b61
- `Claim`
- `Authority`
- `ProofSet`
- `Projection`
- `Exception`
- `Transition`
- `ApprovalDomain`
- `Lease`
- `Capsule`
=======
It is the minimal ordering kernel that governs all of them.
>>>>>>> dev

<<<<<<< HEAD
| Plane           | Meaning                                       | Canonical examples                                                        |
| --------------- | --------------------------------------------- | ------------------------------------------------------------------------- |
| `tao`           | source judgment, constitution, and invariants | `system/tao.md`                                                           |
| `owner`         | canonical subject surfaces                    | `openspec/specs/`, `docs/adr/`, `docs/dec/`, selected `.config/**`        |
| `transition`    | governed change and proof execution           | OpenSpec changes, policy runs, worktree-bounded edits, Temporal execution |
| `chronicle`     | judged execution facts                        | `var/system/chronicle.jsonl`                                              |
| `projection`    | disposable views and remote mirrors           | GitLab, generated docs, dashboards, reports                               |
| `compatibility` | bounded migration residue                     | archived bootstrap-registry snapshot, `YouTrack`, fixed-seat language     |
||||||| cdf0a5b61
Paths, files, directories, commands, and runtime logs are indexes or realizations, not primary
semantic truth.
=======
The Tao system is only fully landed when the following closures hold at the same time:
>>>>>>> dev

<<<<<<< HEAD
`Constitution`, `Method`, `Use`, and `Evidence` are working grammar inside these planes, not extra
planes.
||||||| cdf0a5b61
---
=======
| Closure              | Kernel anchor         | Repository manifestation                                                             | Landing condition                                                                                          |
| -------------------- | --------------------- | ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| `tao` closure        | `tao`                 | `system/tao.md`, ADR-039, principle registry                                         | one objective function governs package, doc, policy, runtime, and collaboration decisions                  |
| `subject` closure    | `subject`             | owner surfaces resolved through `system/pivots.toml`                                 | every active mechanism family resolves to exactly one canonical owner surface                              |
| `transition` closure | `transition`          | OpenSpec change lifecycle, task worktrees, universal gate, Temporal execution        | governed changes enter one transition fabric and declare `reuse`, `extend`, `extract`, or `new`            |
| `chronicle` closure  | `chronicle`           | `var/system/chronicle.jsonl`, `kernel.chronicle` rows, chronicle-derived reports     | judged execution facts are emitted once to Chronicle and other logs become projections                     |
| `projection` closure | projection discipline | GitLab, dashboards, ledgers, local control-plane views, generated docs               | no projection surface silently becomes owner truth or mutation authority                                   |
| `evolution` closure  | `evolve` method       | opportunity discovery, compaction work, left-shifted gates, kernel self-repair loops | Chronicle evidence can trigger new governed transitions against code, docs, workflow, or the kernel itself |
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________

## Full Tao System

The Tao system is not an extra subsystem beside RepoOS, DocOS, OpenSpec, or `di-effect`.

It is the minimal ordering kernel that governs all of them.

The Tao system is only fully landed when the following closures hold at the same time:

| Closure              | Kernel anchor         | Repository manifestation                                                             | Landing condition                                                                                          |
| -------------------- | --------------------- | ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| `tao` closure        | `tao`                 | `system/tao.md`, ADR-039, principle registry                                         | one objective function governs package, doc, policy, runtime, and collaboration decisions                  |
| `subject` closure    | `subject`             | owner surfaces resolved through `system/pivots.toml`                                 | every active mechanism family resolves to exactly one canonical owner surface                              |
| `transition` closure | `transition`          | OpenSpec change lifecycle, task worktrees, universal gate, Temporal execution        | governed changes enter one transition fabric and declare `reuse`, `extend`, `extract`, or `new`            |
| `chronicle` closure  | `chronicle`           | `var/system/chronicle.jsonl`, `kernel.chronicle` rows, chronicle-derived reports     | judged execution facts are emitted once to Chronicle and other logs become projections                     |
| `projection` closure | projection discipline | GitLab, dashboards, ledgers, local control-plane views, generated docs               | no projection surface silently becomes owner truth or mutation authority                                   |
| `evolution` closure  | `evolve` method       | opportunity discovery, compaction work, left-shifted gates, kernel self-repair loops | Chronicle evidence can trigger new governed transitions against code, docs, workflow, or the kernel itself |

If any one of these closures is missing, the repository has a partial kernel only and must not
claim Tao-system convergence yet.

______________________________________________________________________
||||||| cdf0a5b61
## Target File Layout

```text
system/
├── charter.md
├── kernel.schema.json
├── profile.toml
├── exceptions.toml
└── generated/
    ├── graph.json
    └── capsules/
        ├── boot.json
        ├── claim/
        ├── task/
        ├── proof/
        └── handoff/

var/system/
├── leases/
├── handoffs/
├── events.jsonl
├── telemetry.jsonl
└── snapshots/
```

Rules:

1. [`system/`](../../../system/) is the semantic kernel root.
1. `var/system/` is runtime coordination and telemetry only.
1. Generated outputs under `system/generated/` never own truth.
1. Local owner truths remain in their natural domains.

---

## Kernel File Responsibilities

| File                                                              | Responsibility                                                   |
| ----------------------------------------------------------------- | ---------------------------------------------------------------- |
| [`system/charter.md`](../../../system/charter.md)                 | One-page constitutional text for humans                          |
| [`system/kernel.schema.json`](../../../system/kernel.schema.json) | Allowed node and edge kinds for machines                         |
| [`system/profile.toml`](../../../system/profile.toml)             | Project-local claim, owner, proof, and projection bindings       |
| [`system/exceptions.toml`](../../../system/exceptions.toml)       | The only legal exception registry                                |
| `system/generated/graph.json`                                     | Generated machine routing graph                                  |
| `system/generated/capsules/*`                                     | Generated bounded-context views                                  |
| `var/system/*`                                                    | Runtime coordination, leases, handoffs, telemetry, and snapshots |

---

## Universal Verbs

The living system should expose only these verbs:

- `resolve`
- `claim`
- `change`
- `prove`
- `derive`
- `verify`
- `archive`
- `evolve`

Meaning:

- `resolve`: map path, intent, or change to the minimum semantic closure
- `claim`: acquire a lease for a task slice
- `change`: mutate owner truth and realization surfaces only
- `prove`: execute the computed proof closure
- `derive`: regenerate affected projections
- `verify`: enforce kernel laws and transition acceptance
- `archive`: close the transition without polluting current truth
- `evolve`: analyze telemetry and propose compression or simplification

---
=======
If any one of these closures is missing, the repository has a partial kernel only and must not
claim Tao-system convergence yet.

---
>>>>>>> dev

## Collaboration Model

The collaboration kernel is:

`human + coordinator + dynamic workers`

Rules:

1. the human provides incentive, boundary conditions, and final exceptions,
1. the coordinator resolves subjects and slices transitions,
1. workers execute isolated worktree-bounded slices,
1. role labels remain routing vocabulary only, and
1. no fixed seat matrix is architecture truth.
<<<<<<< HEAD
||||||| cdf0a5b61
1. Capsules are generated, not hand-maintained.
1. Deep fetch is opt-in only.
1. No actor should need repo-wide search before capsule resolution.
=======

A role label such as `spec`, `build`, or `verify` is useful only when it sharpens subject routing or
proof closure. It must not become a parallel ontology.
>>>>>>> dev

A role label such as `spec`, `build`, or `verify` is useful only when it sharpens subject routing or
proof closure. It must not become a parallel ontology.

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
## Current Repository Mapping
=======
## Runtime And Persistence Model
>>>>>>> dev

<<<<<<< HEAD
## Runtime And Persistence Model
||||||| cdf0a5b61
### Local Owner Truths To Keep
=======
1. Temporal remains the durable transition executor.
1. Repo-owned canonical local services remain Docker-first.
1. Canonical local PostgreSQL belongs inside Docker when it backs a tracked runtime stack.
1. Persistent database state belongs under `var/tools/<stack>/`.
1. Host-native local PostgreSQL may exist only as break-glass compatibility residue.
>>>>>>> dev

<<<<<<< HEAD
1. Temporal remains the durable transition executor.
1. Repo-owned canonical local services remain Docker-first.
1. Canonical local PostgreSQL belongs inside Docker when it backs a tracked runtime stack.
1. Persistent database state belongs under `var/tools/<stack>/`.
1. Host-native local PostgreSQL may exist only as break-glass compatibility residue.

For this repository, the canonical local PostgreSQL example is the Temporal backing store mounted at
`var/tools/autonomy/temporal-postgres/`.

______________________________________________________________________

## Two Rails Under One Kernel

This repository has two implementation rails under one Tao system:
||||||| cdf0a5b61
- [`openspec/specs/`](../../../openspec/specs/README.md)
- [`openspec/changes/`](../../../openspec/changes/README.md)
- [`docs/adr/accepted/`](../../adr/accepted/)
- [`docs/dec/accepted/`](../../dec/accepted/)
- [`docs/_meta/`](../../_meta/) for docs-domain control data
- [`.config/tooling/repo/meta/`](../../../.config/tooling/repo/meta/README.md) for repo ontology seed data

### Existing Leaves To Attach To Claims

- [`scripts/checks/`](../../../scripts/checks/) as proof leaves
- [`scripts/sync/`](../../../scripts/sync/) as projection leaves
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/) as current runtime host for resolver,
  graph compilation, and migration adapters

### Surfaces To Demote

- duplicate route summaries
- duplicate inventory views
- hand-maintained generated indexes
- waiver residue outside one central exception registry
- path-based authority assumptions
=======
For this repository, the canonical local PostgreSQL example is the Temporal backing store mounted at
`var/tools/autonomy/temporal-postgres/`.
>>>>>>> dev

1. the self-hosting repository system rail: governance, tooling, documentation, collaboration,
   runtime, and proof surfaces; and
1. the `di-effect` capability system rail: the business and technical capability packages that
   ultimately serve real use cases.

<<<<<<< HEAD
These rails do not get separate metaphysics.
||||||| cdf0a5b61
## Destructive Migration Route
=======
## Two Rails Under One Kernel
>>>>>>> dev

<<<<<<< HEAD
They share the same `Tao + Subject + Transition + Chronicle` kernel, the same compaction rule, the
same projection discipline, and the same evidence loop.
||||||| cdf0a5b61
### Phase 0: Freeze
=======
This repository has two implementation rails under one Tao system:
>>>>>>> dev

<<<<<<< HEAD
That is why package topology must separate rails physically while keeping one kernel semantically.
||||||| cdf0a5b61
Stop semantic sprawl.
=======
1. the self-hosting repository system rail: governance, tooling, documentation, collaboration,
   runtime, and proof surfaces; and
1. the `di-effect` capability system rail: the business and technical capability packages that
   ultimately serve real use cases.
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
Actions:
=======
These rails do not get separate metaphysics.
>>>>>>> dev

<<<<<<< HEAD
## Subject Ownership Guidance For This Repo
||||||| cdf0a5b61
1. Freeze new top-level governance surfaces.
1. Forbid new hand-maintained projections unless explicitly approved.
1. Forbid new exception locations outside the planned central registry.
1. Declare [`system/`](../../../system/) as the future kernel root.
=======
They share the same `Tao + Subject + Transition + Chronicle` kernel, the same compaction rule, the
same projection discipline, and the same evidence loop.
>>>>>>> dev

<<<<<<< HEAD
| Subject family                      | Canonical owner                                  |
| ----------------------------------- | ------------------------------------------------ |
| live behavior and change intent     | `openspec/specs/`, `openspec/changes/`           |
| architecture and tooling decisions  | `docs/adr/`, `docs/dec/`, active blueprint chain |
| repo ontology and policy registries | `.config/tooling/repo/**`, `system/pivots.toml`  |
| MCP assembly                        | `.config/tooling/mcp/**`                         |
| package behavior                    | `packages/<name>/`                               |
| docs-domain governance              | `docs/_meta/**` and topic-owning docs            |
| local collaboration runtime         | repo-local control plane plus task worktrees     |
| remote collaboration projection     | GitLab                                           |
||||||| cdf0a5b61
Exit criteria:
=======
That is why package topology must separate rails physically while keeping one kernel semantically.
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
1. No new parallel semantic surfaces are introduced.
=======
---
>>>>>>> dev

<<<<<<< HEAD
## Derived Package Tracks
||||||| cdf0a5b61
### Phase 1: Install The Kernel
=======
## Subject Ownership Guidance For This Repo
>>>>>>> dev

<<<<<<< HEAD
The package array derived from this kernel is not one flat list. It resolves into:
||||||| cdf0a5b61
Add the semantic center without deleting current owner truth.
=======
| Subject family                      | Canonical owner                                  |
| ----------------------------------- | ------------------------------------------------ |
| live behavior and change intent     | `openspec/specs/`, `openspec/changes/`           |
| architecture and tooling decisions  | `docs/adr/`, `docs/dec/`, active blueprint chain |
| repo ontology and policy registries | `.config/tooling/repo/**`, `system/pivots.toml`  |
| MCP assembly                        | `.config/tooling/mcp/**`                         |
| package behavior                    | `packages/<name>/`                               |
| docs-domain governance              | `docs/_meta/**` and topic-owning docs            |
| local collaboration runtime         | repo-local control plane plus task worktrees     |
| remote collaboration projection     | GitLab                                           |
>>>>>>> dev

<<<<<<< HEAD
- a `shared` track for substrate and boundary shells used by both rails,
- a `system` track for the repository self-hosting system, and
- a `capability` track for the `di-effect` capability system.
||||||| cdf0a5b61
Actions:
=======
---
>>>>>>> dev

<<<<<<< HEAD
Current target-state package groups are:
||||||| cdf0a5b61
1. Create [`system/charter.md`](../../../system/charter.md).
1. Create [`system/kernel.schema.json`](../../../system/kernel.schema.json).
1. Create [`system/profile.toml`](../../../system/profile.toml).
1. Create [`system/exceptions.toml`](../../../system/exceptions.toml).
1. Generate `system/generated/graph.json`.
1. Add capsule generators.
1. Add a resolver library under the current repo tooling host.
1. Add a universal verification wrapper.
=======
## Derived Package Tracks
>>>>>>> dev

<<<<<<< HEAD
- `shared`: `di-effect-core`, `di-effect-compat`, `di-effect-stdlib`, `di-effect-contracts`,
  `di-effect-surface`, `di-effect-adapters`, `di-effect-test`
- `system`: `di-effect-governance`, `di-effect-tooling`
- `capability`: `di-effect-ai`, `di-effect-data`, `di-effect-orchestration`,
  `di-effect-observability`, `di-effect-security`
||||||| cdf0a5b61
Exit criteria:
=======
The package array derived from this kernel is not one flat list. It resolves into:
>>>>>>> dev

<<<<<<< HEAD
Implications:
||||||| cdf0a5b61
1. Boot capsule and graph can be generated.
1. At least one core domain resolves end-to-end.
=======
- a `shared` track for substrate and boundary shells used by both rails,
- a `system` track for the repository self-hosting system, and
- a `capability` track for the `di-effect` capability system.
>>>>>>> dev

<<<<<<< HEAD
1. `RepoOS` and `DocOS` are system-track semantics plus shared shells, not separate package roots.
1. `CLI`, `API`, and `Web` are shared surface shells, not separate semantic centers.
1. `DB` and `Cloud` are shared adapter shells, not capability roots.
1. `perf` is residue and must dissolve instead of being preserved as a long-lived host.
||||||| cdf0a5b61
### Phase 2: Bootstrap High-Value Claims
=======
Current target-state package groups are:
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
Map the highest-value domains first.
=======
- `shared`: `di-effect-core`, `di-effect-compat`, `di-effect-stdlib`, `di-effect-contracts`,
  `di-effect-surface`, `di-effect-adapters`, `di-effect-test`
- `system`: `di-effect-governance`, `di-effect-tooling`
- `capability`: `di-effect-ai`, `di-effect-data`, `di-effect-orchestration`,
  `di-effect-observability`, `di-effect-security`
>>>>>>> dev

<<<<<<< HEAD
## Transition Contract
||||||| cdf0a5b61
First claim clusters:
=======
Implications:
>>>>>>> dev

<<<<<<< HEAD
Every important transition should be readable as:
||||||| cdf0a5b61
1. OpenSpec change lifecycle
1. OpenSpec validation and routing
1. Agent entry and workflow surfaces
1. Repo ontology and projections
1. Execution boundary governance
1. Document registry governance
1. Format and baseline governance
=======
1. `RepoOS` and `DocOS` are system-track semantics plus shared shells, not separate package roots.
1. `CLI`, `API`, and `Web` are shared surface shells, not separate semantic centers.
1. `DB` and `Cloud` are shared adapter shells, not capability roots.
1. `perf` is residue and must dissolve instead of being preserved as a long-lived host.
>>>>>>> dev

<<<<<<< HEAD
```text
resolve subject -> decide reuse -> mutate owner -> prove -> inscribe -> record chronicle -> compact residue
```
||||||| cdf0a5b61
Exit criteria:
=======
---
>>>>>>> dev

<<<<<<< HEAD
This is the same kernel discipline whether the change is code, documentation, MCP configuration, policy, or
runtime topology.
||||||| cdf0a5b61
1. These domains resolve from path to owner to proof to projection in one hop.
=======
## Transition Contract
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
### Phase 3: Attach Proof Leaves
=======
Every important transition should be readable as:
>>>>>>> dev

<<<<<<< HEAD
## Minimal Landing Order
||||||| cdf0a5b61
Convert major `check_*` scripts into claim-attached proof sets.
=======
```text
resolve subject -> decide reuse -> mutate owner -> prove -> inscribe -> record chronicle -> compact residue
```
>>>>>>> dev

<<<<<<< HEAD
The kernel should land in one strict order:
||||||| cdf0a5b61
Exit criteria:
=======
This is the same kernel discipline whether the change is code, documentation, MCP configuration, policy, or
runtime topology.
>>>>>>> dev

<<<<<<< HEAD
1. `tao`: freeze objective function and constitution in `system/tao.md` and ADR-039.
1. `subject`: route every governed change to one owner surface through `system/pivots.toml` and
   the owner map in this blueprint.
1. `transition`: require one declared `reuse`, `extend`, `extract`, or `new` decision before
   implementation, and mutate the owner surface inside a worktree-bounded proof path.
1. `chronicle`: record judged execution in `var/system/chronicle.jsonl`; keep reports, registries,
   dashboards, and GitLab as projection or routing surfaces only.
1. `compaction`: when Chronicle shows repeated duplication, repeated escape, or repeated late
   failure, generate one explicit extraction, left-shift, or retirement transition.
||||||| cdf0a5b61
1. Every high-value proof leaf belongs to one claim or one tightly scoped claim cluster.
=======
---
>>>>>>> dev

<<<<<<< HEAD
This order is important. If Chronicle lands before subject routing, the system records noise. If
transition rules land before Tao, the system becomes procedural without a governing objective
function.
||||||| cdf0a5b61
### Phase 4: Attach Projection Leaves
=======
## Minimal Landing Order
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
Convert major `sync_*` and generators into declared projections with provenance.
=======
The kernel should land in one strict order:
>>>>>>> dev

<<<<<<< HEAD
## Complete Landing Order
||||||| cdf0a5b61
Exit criteria:
=======
1. `tao`: freeze objective function and constitution in `system/tao.md` and ADR-039.
1. `subject`: route every governed change to one owner surface through `system/pivots.toml` and
   the owner map in this blueprint.
1. `transition`: require one declared `reuse`, `extend`, `extract`, or `new` decision before
   implementation, and mutate the owner surface inside a worktree-bounded proof path.
1. `chronicle`: record judged execution in `var/system/chronicle.jsonl`; keep reports, registries,
   dashboards, and GitLab as projection or routing surfaces only.
1. `compaction`: when Chronicle shows repeated duplication, repeated escape, or repeated late
   failure, generate one explicit extraction, left-shift, or retirement transition.
>>>>>>> dev

<<<<<<< HEAD
The full Tao-system landing sequence is:
||||||| cdf0a5b61
1. Projections have declared source claims and are reproducible.
=======
This order is important. If Chronicle lands before subject routing, the system records noise. If
transition rules land before Tao, the system becomes procedural without a governing objective
function.
>>>>>>> dev

<<<<<<< HEAD
1. freeze Tao and constitution so every lower mechanism can be judged against one source;
1. complete subject routing so every active mechanism family has one owner and one pivot path;
1. converge transition execution so planning, mutation, proof, and runtime orchestration all enter
   the same governed transition fabric;
1. converge Chronicle so judged execution facts have one canonical stream and all other reports are
   derived;
1. use Chronicle evidence to drive compaction, left-shift, residue retirement, and kernel
   self-repair; and
1. shrink package, doc, and workflow surface area until the physical repo increasingly reflects the
   semantic kernel without staging shells pretending to be permanent roots.
||||||| cdf0a5b61
### Phase 5: Introduce The Universal Gate
=======
---
>>>>>>> dev

<<<<<<< HEAD
Current status:
||||||| cdf0a5b61
Enforce:
=======
## Complete Landing Order
>>>>>>> dev

<<<<<<< HEAD
1. Tao and constitution are active.
1. Subject routing is partially active and still needs stronger physical convergence.
1. Transition execution is partially active and still split across historical script surfaces.
1. Chronicle is active but still coexists with residual telemetry naming and derived reflections.
1. Evolution loops exist, but they are not yet strong enough to guarantee automatic compaction and
   left-shift across the entire repository.
||||||| cdf0a5b61
1. every changed path resolves
1. every claim has one owner
1. owner-truth changes trigger proof closure
1. derived outputs cannot drift
1. exceptions exist only in one registry and always have sunset
=======
The full Tao-system landing sequence is:
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
Exit criteria:
=======
1. freeze Tao and constitution so every lower mechanism can be judged against one source;
1. complete subject routing so every active mechanism family has one owner and one pivot path;
1. converge transition execution so planning, mutation, proof, and runtime orchestration all enter
   the same governed transition fabric;
1. converge Chronicle so judged execution facts have one canonical stream and all other reports are
   derived;
1. use Chronicle evidence to drive compaction, left-shift, residue retirement, and kernel
   self-repair; and
1. shrink package, doc, and workflow surface area until the physical repo increasingly reflects the
   semantic kernel without staging shells pretending to be permanent roots.
>>>>>>> dev

<<<<<<< HEAD
## Minimal Evolution Loop
||||||| cdf0a5b61
1. Graph validity becomes a merge gate.
=======
Current status:
>>>>>>> dev

<<<<<<< HEAD
The kernel needs one recursive loop, not a stack of separate meta systems:
||||||| cdf0a5b61
### Phase 6: Introduce Capsules And Structured Handoff
=======
1. Tao and constitution are active.
1. Subject routing is partially active and still needs stronger physical convergence.
1. Transition execution is partially active and still split across historical script surfaces.
1. Chronicle is active but still coexists with residual telemetry naming and derived reflections.
1. Evolution loops exist, but they are not yet strong enough to guarantee automatic compaction and
   left-shift across the entire repository.
>>>>>>> dev

<<<<<<< HEAD
```text
observe chronicle -> detect repetition or escape -> resolve subject -> choose reuse/extract/new -> execute transition -> prove -> inscribe -> record chronicle -> compact residue
```
||||||| cdf0a5b61
Generate boot, claim, task, proof, and handoff capsules. Add leases and structured handoff runtime
under `var/system/`.
=======
---
>>>>>>> dev

<<<<<<< HEAD
Rules:
||||||| cdf0a5b61
Exit criteria:
=======
## Minimal Evolution Loop
>>>>>>> dev

<<<<<<< HEAD
1. the same loop governs business code, docs, policy, collaboration, and the kernel itself,
1. "meta-thinking" is simply the loop applied to tao, owner, transition, or chronicle subjects,
   not a second operating system, and
1. higher-order reflection stays MECE by re-entering the same loop at a different subject, instead
   of inventing extra permanent layers.
||||||| cdf0a5b61
1. One actor can operate from boot plus task plus claim capsules only.
1. Multi-actor work can proceed via leases and handoff capsules.
=======
The kernel needs one recursive loop, not a stack of separate meta systems:
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
### Phase 7: Delete Duplicate Views
=======
```text
observe chronicle -> detect repetition or escape -> resolve subject -> choose reuse/extract/new -> execute transition -> prove -> inscribe -> record chronicle -> compact residue
```
>>>>>>> dev

<<<<<<< HEAD
## Migration Rules
||||||| cdf0a5b61
Delete or demote:
=======
Rules:
>>>>>>> dev

<<<<<<< HEAD
1. `system/pivots.toml` is the active machine registry.
1. Historical bootstrap-registry payloads live only under `system/archive/`.
1. `var/system/chronicle.jsonl` is the active fact stream.
1. `var/tools/agents/**` remains local coordination projection state only.
1. `control_plane` is the local default authority plane.
1. GitLab is the remote projection and rebuild plane.
1. `YouTrack` may remain temporarily as compatibility residue only.
1. Repeated explanations and implementations must trigger compaction work.
||||||| cdf0a5b61
1. duplicate route summaries
1. manual inventories that only mirror graph edges
1. duplicate index metadata
1. waiver residue outside the exception registry
1. empty baselines and zero-debt placeholder shells
=======
1. the same loop governs business code, docs, policy, collaboration, and the kernel itself,
1. "meta-thinking" is fully the loop applied to tao, owner, transition, or chronicle subjects,
   not a second operating system, and
1. higher-order reflection stays MECE by re-entering the same loop at a different subject, instead
   of inventing extra permanent layers.
>>>>>>> dev

<<<<<<< HEAD
______________________________________________________________________
||||||| cdf0a5b61
Exit criteria:

1. Authority count and manual projection count both decrease materially.

### Phase 8: Hard Validation By Thought Experiment

Required drills:

1. path relocation drill
1. tool swap drill
1. package split drill
1. projection deletion and regeneration drill
1. exception expiry drill
1. historical import drill
1. new actor cold boot drill
1. new domain expansion drill

Exit criteria:

1. Kernel remains unchanged.
1. Only profile or adapters vary.
1. Semantics remain stable.

### Phase 9: Turn On `evolve`

Emit telemetry, detect simplification opportunities, and auto-produce compression proposals.

Exit criteria:

1. The system proposes simplification from evidence rather than accumulating ad hoc policy.

---
=======
---

## Migration Rules

1. `system/pivots.toml` is the active machine registry.
1. Historical bootstrap-registry payloads live only under `system/archive/`.
1. `var/system/chronicle.jsonl` is the active fact stream.
1. `var/tools/agents/**` remains local coordination projection state only.
1. `control_plane` is the local default authority plane.
1. GitLab is the remote projection and rebuild plane.
1. `YouTrack` may remain temporarily as compatibility residue only.
1. Repeated explanations and implementations must trigger compaction work.

---
>>>>>>> dev

## Acceptance Criteria

1. A new change can be routed to one subject owner without introducing a parallel semantic center.
1. A worker can execute from a task worktree plus tracked context refs without seat-specific
   ontology.
1. A repeated capability implementation is forced toward reuse, extraction, or explicit exception.
1. GitLab can disappear temporarily without breaking local canonical execution.
1. `YouTrack` can disappear permanently without breaking the kernel.
1. Canonical local PostgreSQL continues to run inside Docker with recoverable repo-local state.
1. Chronicle remains sufficient to reconstruct what was judged and why.
