---
Status: stable
Date: 2026-04-14
---

# Subject-Transition Kernel Blueprint

- **Status**: Active
- **Last Updated**: 2026-04-10

## Purpose

Define the minimal repository kernel that can generate the rest of the operating system without
introducing a second semantic center.

The active design now centers on the subject-transition kernel. The earlier historical filename
residue has been retired. The irreducible anchors are:

`Tao + Subject + Transition + Chronicle`

This blueprint is the semantic compression layer that binds RepoOS, DocOS, OpenSpec, local
collaboration, Docker-first runtime, and evolution feedback into one readable kernel grammar.

The canonical executable chain unfolded from those anchors is:

`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`

---

## Kernel Compression

### Tao

The objective function:

1. entropy must not increase,
1. required context must not increase,
1. repeated late failures must move left, and
1. repeated parallel expression must compact.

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
1. bind the applicable contract boundary,
1. normalize intent through `ir`,
1. declare `reuse`, `extend`, `extract`, or `new`,
1. mutate the owner surface instead of shadow copies,
1. prove the intended closure, and
1. emit enough inscriptions for replay and review.

### Chronicle

The only execution truth stream.

Chronicle records what actually happened, with timestamps, proof ids, principle ids, subject refs,
inscription refs, and escape signals. Reports, ledgers, dashboards, and generated views are all
projections of Chronicle or of canonical owner surfaces.

1. entropy must not increase,
1. required context must not increase,
1. repeated late failures must move left, and
1. repeated parallel expression must compact.

---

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

GitLab, dashboards, generated indexes, JSON exports, and render products are projection planes. They
may aid collaboration, but they do not own truth.

### Worktree Parallelism

Tracked local parallel execution happens in `task/*` worktrees. Parallelism comes from isolated
mutation slices, not from fixed seats.

### Docker-First Local Persistence

If a local service is canonical to repo-owned runtime operation, it runs in Docker and persists
under `var/tools/<stack>/`.

### Chronicle Wins

When a bootstrap or projection surface disagrees with Chronicle, Chronicle wins and the other
surface is residue.

The only execution truth stream.

---

## Planes Derived From The Kernel

| Plane           | Meaning                                       | Canonical examples                                                                             |
| --------------- | --------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `tao`           | source judgment, constitution, and invariants | `system/tao.md`                                                                                |
| `owner`         | canonical subject surfaces                    | `openspec/specs/`, `docs/decisions/adr/`, `docs/decisions/dec/`, selected `.config/**`         |
| `transition`    | governed change and proof execution           | OpenSpec changes, policy runs, worktree-bounded edits, Temporal execution                      |
| `chronicle`     | judged execution facts                        | `var/system/chronicle.jsonl`                                                                   |
| `projection`    | disposable views and remote mirrors           | GitLab, generated docs, dashboards, reports                                                    |
| `compatibility` | bounded migration residue                     | archived bootstrap-registry snapshot, historical second-authority residue, fixed-seat language |

`Constitution`, `Method`, `Use`, and `Evidence` are working grammar inside these planes, not extra
planes.

### Chronicle Wins

---

## Full Tao System

The Tao system is not an extra subsystem beside RepoOS, DocOS, OpenSpec, or `di-effect`.

It is the minimal ordering kernel that governs all of them.

The Tao system is only fully landed when the following closures hold at the same time:

| Closure              | Kernel anchor         | Repository manifestation                                                             | Landing condition                                                                                          |
| -------------------- | --------------------- | ------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| `tao` closure        | `tao`                 | `system/tao.md`, ADR-039, principle registry                                         | one objective function governs package, doc, policy, runtime, and collaboration decisions                  |
| `subject` closure    | `subject`             | owner surfaces resolved through `system/routing.toml`                                | every active mechanism family resolves to exactly one canonical owner surface                              |
| `transition` closure | `transition`          | OpenSpec change lifecycle, task worktrees, universal gate, Temporal execution        | governed changes enter one transition fabric and declare `reuse`, `extend`, `extract`, or `new`            |
| `chronicle` closure  | `chronicle`           | `var/system/chronicle.jsonl`, `kernel.chronicle` rows, chronicle-derived reports     | judged execution facts are emitted once to Chronicle and other logs become projections                     |
| `projection` closure | projection discipline | GitLab, dashboards, ledgers, local control-plane views, generated docs               | no projection surface silently becomes owner truth or mutation authority                                   |
| `evolution` closure  | `evolve` method       | opportunity discovery, compaction work, left-shifted gates, kernel self-repair loops | Chronicle evidence can trigger new governed transitions against code, docs, workflow, or the kernel itself |

If any one of these closures is missing, the repository has a partial kernel only and must not claim
Tao-system convergence yet.

---

## Collaboration Model

The collaboration kernel is:

`human + coordinator + dynamic workers`

Rules:

1. the human provides incentive, boundary conditions, and final exceptions,
1. the coordinator resolves subjects and slices transitions,
1. workers execute isolated worktree-bounded slices,
1. role labels remain routing vocabulary only, and
1. no fixed seat matrix is architecture truth.

A role label such as `spec`, `build`, or `verify` is useful only when it sharpens subject routing or
proof closure. It must not become a parallel ontology.

A role label such as `spec`, `build`, or `verify` is useful only when it sharpens subject routing or
proof closure. It must not become a parallel ontology.

---

## Runtime And Persistence Model

1. Temporal remains the durable transition executor.
1. Repo-owned canonical local services remain Docker-first.
1. Canonical local PostgreSQL belongs inside Docker when it backs a tracked runtime stack.
1. Persistent database state belongs under `var/tools/<stack>/`.
1. Host-native local PostgreSQL may exist only as break-glass compatibility residue.

For this repository, the canonical local PostgreSQL example is the Temporal backing store mounted at
`var/tools/autonomy/temporal-postgres/`.

1. the self-hosting repository system rail: governance, tooling, documentation, collaboration,
   runtime, and proof surfaces; and
1. the `di-effect` capability system rail: the business and technical capability packages that
   ultimately serve real use cases.

---

## Two Rails Under One Kernel

This repository has two implementation rails under one Tao system:

1. the self-hosting repository system rail: governance, tooling, documentation, collaboration,
   runtime, and proof surfaces; and
1. the `di-effect` capability system rail: the business and technical capability packages that
   ultimately serve real use cases.

These rails do not get separate metaphysics.

They share the same `Tao + Subject + Transition + Chronicle` kernel, the same compaction rule, the
same projection discipline, and the same evidence loop.

That is why package topology must separate rails physically while keeping one kernel semantically.

---

## Subject Ownership Guidance For This Repo

| Subject family                      | Canonical owner                                                      |
| ----------------------------------- | -------------------------------------------------------------------- |
| live behavior and change intent     | `openspec/specs/`, `openspec/changes/`                               |
| architecture and tooling decisions  | `docs/decisions/adr/`, `docs/decisions/dec/`, active blueprint chain |
| repo ontology and policy registries | `.config/tooling/repo/**`, `system/routing.toml`                     |
| MCP assembly                        | `.config/tooling/mcp/**`                                             |
| package behavior                    | `packages/<name>/`                                                   |
| docs-domain governance              | `docs/_meta/**` and topic-owning docs                                |
| local collaboration runtime         | repo-local control plane plus task worktrees                         |
| remote collaboration projection     | GitLab                                                               |

---

## Derived Package Tracks

The package array derived from this kernel is not one flat list. It resolves into:

- a `shared` track for substrate used by both rails,
- a `system` track for the repository self-hosting system, and
- a `capability` track for the `di-effect` capability system.

Current target-state package groups are:

- `shared`: `di-effect-core`, `di-effect-stdlib`, `di-effect-contracts`,
  `di-effect-core (runtime.invocation)`, `di-effect-adapters`, `di-effect-test`
- `system`: `di-effect-governance`, `di-effect-tooling`
- `capability`: `di-effect-ai`, `di-effect-data`, `di-effect-orchestration`,
  `di-effect-observability`, `di-effect-security`

Implications:

1. `RepoOS` and `DocOS` are system-track semantics plus shared shells, not separate package roots.
1. `CLI`, `API`, and `Web` are shared surface shells, not separate semantic centers.
1. `DB` and `Cloud` are shared adapter shells, not capability roots.
1. `perf` is residue and must dissolve instead of being preserved as a long-lived host.

---

## Transition Contract

Every important transition should be readable as:

```text
resolve subject -> bind contract -> normalize ir -> decide reuse -> execute transition -> inscribe -> prove -> record chronicle -> compact residue
```

This is the same kernel discipline whether the change is code, documentation, MCP configuration,
policy, or runtime topology.

---

## Minimal Landing Order

The kernel should land in one strict order:

1. `tao`: freeze objective function and constitution in `system/tao.md` and ADR-039.
1. `subject`: route every governed change to one owner surface through `system/routing.toml` and the
   owner map in this blueprint.
1. `contract`: bind machine-readable subject boundaries before mutation starts.
1. `ir`: normalize governed change intent into a portable execution form before runtime execution.
1. `transition`: require one declared `reuse`, `extend`, `extract`, or `new` decision before
   implementation, and execute the owner-surface mutation inside a worktree-bounded proof path.
1. `chronicle`: record judged execution in `var/system/chronicle.jsonl`; keep reports, registries,
   dashboards, and GitLab as projection surfaces only.
1. `evolve`: when Chronicle shows repeated duplication, repeated escape, or repeated late failure,
   generate one explicit extraction, left-shift, or retirement transition.

This order is important. If Chronicle lands before subject routing, the system records noise. If
transition rules land before Tao, the system becomes procedural without a governing objective
function.

---

## Complete Landing Order

The full Tao-system landing sequence is:

1. freeze Tao and constitution so every lower mechanism can be judged against one source;
1. complete subject routing so every active mechanism family has one owner and one canonical routing
   path;
1. converge subject contracts so machine-readable boundaries are declared once and reused
   everywhere;
1. converge `ir` so planning, mutation, proof, and runtime orchestration share one normalized
   handoff;
1. converge transition execution so worktree planning, OpenSpec change flow, proof, and Temporal
   runtime all enter the same governed transition fabric;
1. converge Chronicle so judged execution facts have one canonical stream and all other reports are
   derived;
1. use Chronicle evidence to drive compaction, left-shift, residue retirement, and kernel
   self-repair; and
1. shrink package, doc, and workflow surface area until the physical repo increasingly reflects the
   semantic kernel without staging shells pretending to be permanent roots.

Current status:

1. Tao and constitution are active.
1. Subject routing is partially active and still needs stronger physical convergence.
1. Contract and `ir` convergence are partially active and still split across historical package and
   workflow surfaces.
1. Transition execution is partially active and still split across historical script surfaces.
1. Chronicle is active but still coexists with residual telemetry naming and derived reflections.
1. Evolution loops exist, but they are not yet strong enough to guarantee automatic compaction and
   left-shift across the entire repository.

---

## Minimal Evolution Loop

The kernel needs one recursive loop, not a stack of separate meta systems:

```text
observe chronicle -> detect repetition or escape -> resolve subject -> bind contract -> normalize ir -> choose reuse/extract/new -> execute transition -> inscribe -> prove -> record chronicle -> compact residue
```

Rules:

1. the same loop governs business code, docs, policy, collaboration, and the kernel itself,
1. "meta-thinking" is fully the loop applied to tao, owner, transition, or chronicle subjects, not a
   second operating system, and
1. higher-order reflection stays MECE by re-entering the same loop at a different subject, instead
   of inventing extra permanent layers.

---

## Migration Rules

1. `system/routing.toml` is the active machine registry.
1. Historical bootstrap-registry payloads live only under `system/archive/`.
1. `var/system/chronicle.jsonl` is the active fact stream.
1. `var/tools/control_plane/**` remains local coordination projection state only.
1. `control_plane` is the local default authority plane.
1. GitLab is the remote projection and rebuild plane.
1. Historical second-authority residue may remain temporarily as compatibility residue only.
1. Repeated explanations and implementations must trigger compaction work.

---

## Acceptance Criteria

1. A new change can be routed to one subject owner without introducing a parallel semantic center.
1. A worker can execute from a task worktree plus tracked context refs without seat-specific
   ontology.
1. A repeated capability implementation is forced toward reuse, extraction, or explicit exception.
1. GitLab can disappear temporarily without breaking local canonical execution.
1. Historical second-authority residue can disappear permanently without breaking the kernel.
1. Canonical local PostgreSQL continues to run inside Docker with recoverable repo-local state.
1. Chronicle remains sufficient to reconstruct what was judged and why.
