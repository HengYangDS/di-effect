---
Status: stable
Date: 2026-04-14
---

# ADR-041: MECE Package Ontology and Extension Modes

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-04-11
- **Updated**: 2026-04-11
- **Latest Version**: 1.1
- **Scope**: [di-effect](../../../README.md) / Global / Package Ontology
- **Constraints**: See [Constraints](#constraints)
- **Last Updated**: 2026-04-11
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: [ADR-040](adr-040-package-topology-and-canonical-host-convergence.md)
> compresses the current package set and removes thin residue on the existing surface. This ADR goes
> one level deeper: it defines the target package ontology after allowing destructive refactoring of
> overloaded hosts.

---

## Background

The repository currently has two simultaneous package problems:

- too many thin top-level packages that should never have existed as first-class roots
- several retained large packages that are still semantic junk drawers

The first problem was addressed in [ADR-040](adr-040-package-topology-and-canonical-host-convergence.md).
The second problem remains:

- [`di-effect-core`](../../../packages/di-effect-core/README.md) still mixes kernel semantics with
  generic utility surfaces such as normalization, optional dependency helpers, graph helpers, and
  serde support
- [`di-effect-data`](../../../packages/di-effect-data/README.md) mixes contracts, registries,
  runtime, streaming, and IO descriptions
- [`di-effect-tooling`](../../../packages/di-effect-tooling/README.md) is not one package but many
  unrelated systems stored under one name
- [`di-effect-cli`](../../../packages/di-effect-cli/README.md) is too narrow in name for the actual
  local human and agent surface the repository needs
- [`di-effect-core (dissolved)`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience/__init__.py) is a cross-cutting residue bucket,
  not a clean ontology
- [`di-effect-data (dataeng)`](../../../packages/di-effect-data/src/di_effect_data/dataeng/__init__.py) is an execution slice of the
  data domain, not an independent root
- the package model still reads as one flattened list even though the repository is a self-hosting
  system plus the `di-effect` capability system under one kernel

That means the current package array is still not MECE.

---

## Problem Statement

**Core Question**: What package ontology minimizes top-level entities while keeping every retained
package a single semantic owner, explicitly expressing the self-hosting system and the `di-effect`
capability system, and what extension modes should the repository prefer beyond simple plugins and
optional dependencies?

### First-Principles Requirements - Invariants

- **One package one ontology**: a retained top-level package owns one kind of thing, not a bundle
  of loosely related responsibilities.
- **Contracts before providers**: provider-neutral declarations must be separated from
  provider-specific integrations.
- **Capability before surface**: domain semantics must be separated from delivery protocols and user
  entrypoints.
- **Governance before tooling**: policy and state-machine meaning must not be buried inside build
  helpers.
- **Dual-track clarity**: package design must make the repository self-hosting system and the
  `di-effect` capability system readable without creating a second kernel.
- **Proof separation**: verification support must remain distinct from runtime realization.
- **Compaction**: if a package exists only because of historical implementation detail, it must fold
  into a canonical host or disappear.

### Non-Goals

- preserving historical package names indefinitely
- keeping a package alive because it has publishable artifacts
- introducing a second ontology beside the package ontology described here

---

## Constraints

- **Kernel continuity**: [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)
  remains the repo kernel.
- **Current-state enforcement**: the live machine SSOT in
  [`package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml) continues to track
  packages that physically exist today.
- **No semantic loss**: package count may shrink and files may move aggressively, but capability
  coverage and expressive power must not regress.
- **Local-first parallelism**: worktree-first human + agent execution remains mandatory.

---

## Precedence Rule

This ADR is constrained by one strict rule:

`kernel skeleton first, package ontology second`

Package names, folder layout, surface count, provider count, worker count, and deployment form are
all replaceable. The kernel skeleton is not.

If a package plan conflicts with the kernel skeleton, the package plan is wrong.

---

## Decision

**Selected Approach**: Keep the kernel anchored on `Tao + Subject + Transition + Chronicle`,
introduce three first-class intermediate structures `Contract + IR + Inscription`, and treat the
package array as a derived realization shell rather than as the primary system model.

### Kernel Skeleton

The irreducible kernel remains:

1. `tao`
1. `subject`
1. `transition`
1. `chronicle`

These are the only semantic anchors.

### Intermediate Structures

To keep the kernel compilable without semantic drift, the system needs three explicit intermediate
structures:

1. `contract`
1. `ir`
1. `inscription`

They are not parallel truth centers. They are the minimum grammar that makes the kernel executable,
portable, and evolvable.

### Derived Shells

Everything else is a replaceable shell:

1. `package`
1. `surface`
1. `adapter`
1. `worker`
1. `artifact`
1. `projection`
1. `proof`

These shells may be reorganized destructively as long as they preserve the kernel and intermediate
structures.

### Operational Chain

The governing chain for the repository is:

`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`

This chain is more fundamental than any package boundary.

### Derived Package Ontology

Given that kernel skeleton, the package array should be derived from two semantic tracks plus one
shared track:

1. `shared`: substrate and boundary shells used by both rails
1. `system`: the self-hosting repository system
1. `capability`: the `di-effect` capability system

Track is not a new kernel. It is only a derived partition of replaceable package shells.

Within those tracks, package roles stay minimal:

1. `kernel`
1. `foundation`
1. `contracts`
1. `subject`
1. `surface`
1. `adapter`
1. `operations`
1. `proof`

The target canonical package array is therefore:

| Track        | Role         | Canonical package                     | Meaning                                                          |
| ------------ | ------------ | ------------------------------------- | ---------------------------------------------------------------- |
| `shared`     | `kernel`     | `di-effect-core`                      | pure kernel semantics                                            |
| `shared`     | `foundation` | `di-effect-compat`                    | version and runtime compatibility boundary                       |
| `shared`     | `foundation` | `di-effect-stdlib`                    | generic utility substrate                                        |
| `shared`     | `contracts`  | `di-effect-contracts`                 | provider-neutral declarations, schemas, registries, manifests    |
| `shared`     | `surface`    | `di-effect-core (runtime.invocation)` | CLI, MCP, API, web, and other invocation surfaces                |
| `shared`     | `adapter`    | `di-effect-adapters`                  | provider-specific integrations and backend bindings              |
| `shared`     | `proof`      | `di-effect-test`                      | shared verification helpers and fixtures                         |
| `system`     | `subject`    | `di-effect-governance`                | subject-transition-chronicle and repository governance semantics |
| `system`     | `surface`    | `di-effect-cli`                       | local human and agent interaction shell for the repository       |
| `system`     | `operations` | `di-effect-tooling`                   | build, sync, generation, packaging, docsops, quality automation  |
| `capability` | `subject`    | `di-effect-ai`                        | provider-neutral agent and model semantics                       |
| `capability` | `subject`    | `di-effect-data`                      | data-domain runtime and transforms                               |
| `capability` | `subject`    | `di-effect-orchestration`             | provider-neutral orchestration semantics                         |
| `capability` | `subject`    | `di-effect-observability`             | provider-neutral observation semantics                           |
| `capability` | `subject`    | `di-effect-security`                  | provider-neutral security semantics                              |

There is intentionally no target-state root package for `db`, `cloud`, `api`, `web`, or `perf`.
Those are staging shells or residue, not ontology anchors. `di-effect-cli` is treated differently:
its current substance is predominantly repository-system interaction, so it remains the canonical
system surface instead of being misclassified as a shared invocation root.

`di-effect-core (runtime.invocation)` and `di-effect-adapters` now exist physically and own the shared invocation and
adapter substrates. During migration, the current physical hosts
[`di-effect-core (runtime.invocation.api)`](../../../packages/di-effect-core/src/di_effect_core/runtime/invocation/api/__init__.py),
[`di-effect-core (runtime.invocation.web)`](../../../packages/di-effect-core/src/di_effect_core/runtime/invocation/web/__init__.py),
[`di-effect-db`](../../../packages/di-effect-adapters/src/di_effect_adapters/db/__init__.py), and
[`di-effect-cloud`](../../../packages/di-effect-adapters/src/di_effect_adapters/cloud/__init__.py) may temporarily serve as staging
hosts around transport-specific or provider-specific residue until the target packages fully absorb
their shared concerns.

### Why `subject` Replaces `capability` As The General Role Name

`di-effect-governance` is not merely one business capability. It is the semantic owner of the
self-hosting system. The role name therefore needs to work for both tracks. `subject` does that.

The capability track still contains business/domain subjects, but the role name no longer assumes
that every non-foundation package is a business capability package.

### Shared Track Is Not A Third Semantic Center

The shared track does not violate the dual-track model because it owns only substrate and shell
concerns that both rails need:

- kernel semantics,
- shared utility foundation,
- stable contracts and IR types,
- invocation shells,
- provider shells, and
- proof helpers.

It is pre-track or boundary material, not a rival operating center beside the system and capability
tracks.

---

## Structural Skeleton

Package ontology alone is not enough. The repository skeleton must explicitly distinguish anchors,
intermediate structures, and replaceable shells.

### Anchors

| Anchor       | Meaning                                     | Primary owner                                            |
| ------------ | ------------------------------------------- | -------------------------------------------------------- |
| `tao`        | objective function and invariants           | `system/tao.md` plus accepted architecture decisions     |
| `subject`    | canonical semantic object with one owner    | capability and governance packages                       |
| `transition` | governed movement over one or more subjects | worktree-bounded changes, policy runs, runtime execution |
| `chronicle`  | canonical judged execution memory           | `di-effect-governance` and the chronicle fact stream     |

### Intermediate Structures

| Structure     | Meaning                                                         | Primary owner                                                   |
| ------------- | --------------------------------------------------------------- | --------------------------------------------------------------- |
| `contract`    | stable typed declaration and schema                             | `di-effect-contracts`                                           |
| `ir`          | normalized internal representation that survives shell churn    | `di-effect-contracts` type layer plus capability-owned builders |
| `inscription` | tracked marked output carried into or out of chronicle judgment | governance and surface/adaptor compilers                        |

### Replaceable Shells

| Shell        | Meaning                                              | Typical owners                                       |
| ------------ | ---------------------------------------------------- | ---------------------------------------------------- |
| `package`    | code organization shell                              | package array                                        |
| `surface`    | human or agent invocation shell                      | CLI, MCP, API, web                                   |
| `adapter`    | provider-specific backend shell                      | databases, cloud, AI, observability, orchestrators   |
| `worker`     | asynchronous or remote execution shell               | Temporal and future worker fabrics                   |
| `artifact`   | distributed or generated material shell              | packaged configs, OCI bundles, Wasm modules, reports |
| `projection` | disposable derived view                              | GitLab, dashboards, indexes, exports                 |
| `proof`      | verification closure over transitions and chronicles | tests, checks, drills, acceptance lanes              |

The package array must serve this skeleton instead of replacing it.

### Why `IR` Must Be First-Class

Without `IR`, the system keeps coupling:

- contracts directly to providers
- contracts directly to surfaces
- runtime execution directly to source documents
- chronicle rows directly to ad hoc command output

That is the root cause of repeated rewrites and broken reuse.

`IR` is therefore mandatory. But it is not a junk-drawer package. It is an intermediate structure
with strict ownership:

- `contracts` owns the type definitions, schemas, and invariants of IR
- capability packages own semantic lowering from subject models into IR
- `surface` owns projection from IR to user-facing invocation forms
- `adapters` own projection from IR to provider-native payloads
- `governance` owns chronicle IR for judged execution memory
- `proof` owns validation fixtures and acceptance checks around IR stability

### IR Strata

The repository should use four IR strata, not one monolithic IR blob:

| IR stratum      | Purpose                                                       | Typical examples                                                     |
| --------------- | ------------------------------------------------------------- | -------------------------------------------------------------------- |
| `semantic_ir`   | provider-neutral meaning of a capability                      | pipeline IR, policy IR, lineage IR, task kernel IR                   |
| `projection_ir` | normalized material ready for surface or provider compilation | MCP composition model, CLI command model, API route model            |
| `execution_ir`  | runtime-ready transition payloads and worker inputs           | Temporal workflow/activity payload models, run plans, dispatch units |
| `chronicle_ir`  | durable judged facts and evidence rows                        | chronicle events, evidence rows, reflection facts, handoff facts     |

This prevents one IR from trying to represent design meaning, runtime payload, and durable evidence
all at once.

### Compiler Direction

The correct structural direction is:

`subject -> contract -> ir -> transition -> inscription -> chronicle`

and never:

- provider -> contract
- surface -> capability semantics
- evidence export -> source truth

`proof` and `projection` close over this chain; they do not replace it.

This is the skeleton that allows destructive package refactoring without semantic collapse.

---

## Why This Is More Correct Than The Current Array

### `di-effect-core` Must Narrow

Target `core` scope is:

- result algebra
- effect/computation semantics
- injector
- scope lifecycle
- keys, markers, registry, compiler
- kernel exceptions and policy engine semantics

The following current `core` contents are not kernel-owning and must leave:

- generic normalization helpers
- optional dependency wrappers
- generic graph helpers
- serde helpers
- env/config helpers
- generic collections that are not injector-specific

### `di-effect-stdlib` Must Become The True Utility Substrate

Target `stdlib` scope is:

- text, io, resources, config loading, typeguards, casting
- normalization helpers
- generic collections
- generic graph helpers
- serde helpers
- optional dependency support that is not kernel-semantic

### `di-effect-contracts` Is A Necessary New Entity

The repository currently scatters declarative truth across `data`, `governance`, and `tooling`.
That is the main reason large packages keep becoming junk drawers.

`di-effect-contracts` owns only declarations:

- pipeline specs and IR contracts
- metadata registries and policy schemas
- IO spec shapes
- manifest schemas
- package metadata schemas
- chronicle row/event schemas
- MCP assembly/catalog/runtime schemas
- OpenSpec capability registries and taxonomy declarations

It does **not** own runtime execution, provider clients, or command entrypoints.

### `di-effect-data (dataeng)` Must Fold Into `di-effect-data`

Data engineering is not a separate ontology. It is one execution face of the data domain.
`dataframes`, transforms, quality execution, connector orchestration, and distributed data
execution belong under one data capability root once contracts are extracted.

### `di-effect-core (dissolved)` Must Dissolve

`perf` is not one thing. It currently mixes:

- generic parallel/runtime helpers
- caching backends
- resilience helpers
- optimization helpers

Those must be redistributed by ontology:

- kernel/runtime semantics -> `di-effect-core`
- generic utilities -> `di-effect-stdlib`
- provider-specific cache/backoff connectors -> `di-effect-adapters`
- observability-facing runtime telemetry hooks -> `di-effect-observability`

### `di-effect-tooling` Must Narrow To Operations Only

`tooling` should own automation, not repository meaning.

It keeps:

- sync/check/generate/build flows
- docsops, packaging, lint, process, git automation
- repo layout and artifact generation automation

It loses:

- governance semantics
- task/worktree state-machine semantics
- CLI/MCP/API/web invocation surfaces
- provider-specific runtime integrations

### `di-effect-governance` Must Absorb Governance Meaning

`governance` becomes the semantic owner of:

- subject, transition, chronicle
- worktree/task execution state models
- governance policy semantics
- lineage/governed relationship models
- repository self-correction loops and reflection facts

### `di-effect-core (runtime.invocation)` Must Own Invocation

All human-facing or agent-facing entry surfaces belong together:

- CLI commands
- MCP servers and prompts/resources/tools
- API protocol entrypoints
- web handlers and request/session surfaces

The surface package owns invocation and interaction shape, not core meaning and not provider
backend implementations.

### `di-effect-adapters` Must Own Providers

All provider-specific backend bindings belong together:

- database connectors
- cloud connectors
- AI provider adapters
- observability backend adapters
- orchestrator-specific exporters
- message-bus and storage integrations

This separates stable contracts and capability semantics from vendor churn.

### `RepoOS` And `DocOS` Are Not Package Roots

`RepoOS` and `DocOS` remain useful reading names for repository self-hosting mechanisms, but they do
not justify separate top-level packages. Their package realization sits inside the system track plus
shared shells:

- governance meaning -> `di-effect-governance`
- automation and operations -> `di-effect-tooling`
- invocation surfaces -> `di-effect-core (runtime.invocation)`
- provider shells -> `di-effect-adapters`

---

## Future-Proofing Axes

The skeleton must already reserve space for the repository's higher-order future, so that new
systems extend the same architecture instead of creating parallel control planes.

### 1. Multi-Surface Growth

New delivery surfaces must enter through `surface`, compile from shared IR, and write Chronicle
through the same governance path.

### 2. Multi-Provider Growth

New vendors must enter through `adapters` behind existing contracts and projection IR instead of
forking capability semantics.

### 3. Multi-Worker Growth

New asynchronous or remote execution paths must consume `execution_ir` and emit `chronicle_ir`
instead of inventing provider-local runtime state models.

### 4. Self-Evolution Growth

Reflection, residue detection, refactor opportunity mining, and policy tightening must be governed
as Chronicle facts plus governance transitions, not as ad hoc scripts with isolated memory.

### 5. Artifact Growth

Generated docs, reports, packaged configs, MCP manifests, examples, and exported runtime payloads
must all be projections from contract or IR owners. None of them may become semantic truth.

### 6. Replacement Growth

Any future replacement of CLI hosts, MCP hosts, workflow backends, packaging backends, or storage
backends must preserve the skeleton roles rather than dragging ownership with the old implementation.

### 7. Model-Assisted Growth

Agentic planning, review, routing, and self-correction must read and write through the same
subject/contract/chronicle structure. Model intelligence is not a new ontology.

---

## Thought Experiments

The design was stress-tested against the following cases. A case passes only if the kernel anchors
stay stable and ownership does not move upward into a projection shell.

### 1. Replace GitLab

If GitLab is replaced, only projection and remote collaboration shells change. `tao`, `subject`,
`contract`, `ir`, and `chronicle` do not move.

### 2. Replace Temporal

If Temporal is replaced, only worker and execution shells change. `execution_ir` and Chronicle
ownership remain stable.

### 3. Replace MCP Or CLI Host

If the repository changes its local AI or command host, only surface shells change. Subject
ownership, contracts, IR, and Chronicle do not move.

### 4. Replace PostgreSQL Or Local Persistence Form

If a canonical local persistence technology changes, the runtime substrate and adapter shells may
change, but the kernel still records the same transitions and Chronicle facts.

### 5. Add A New Business Domain

A new business domain should add new subjects, contracts, IR builders, and capability realization.
It must not create a second kernel or a second governance center.

### 6. Rewrite Package Boundaries Completely

Packages may be split, merged, renamed, or retired as long as subject ownership, contract
ownership, IR stability, and Chronicle continuity survive.

### 7. Kernel Self-Modification

If the self-evolution machinery is itself modified, the change still re-enters the same kernel as a
governed subject and transition. There is no need for a second meta-operating system.

### 8. Air-Gapped Local Recovery

If remote projection disappears temporarily, the repository must still execute locally through
worktrees, local surfaces, Docker-first runtime, and Chronicle continuity.

### 9. New Artifact Distribution Form

If extension shipping moves to OCI artifacts, Wasm components, or another form, only artifact and
adapter shells change. Contracts and IR remain authoritative.

### 10. Large-Scale Residue Erasure

If historical residue is removed aggressively, the system still compiles because the skeleton is
rooted in anchors and intermediate structures, not in the historical package array.

---

## Target Fold Map

| Current package                           | Target state                                                                                          |
| ----------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `di-effect-core (runtime.async_)`         | fold into `di-effect-core` or `di-effect-stdlib` by ontology                                          |
| `di-effect-stdlib (collections.bidict)`   | fold into `di-effect-stdlib`                                                                          |
| `di-effect-core (collections.fp)`         | fold into `di-effect-core`                                                                            |
| `di-effect-data (dataeng)`                | fold into `di-effect-data`                                                                            |
| `di-effect-data (dataframe)`              | fold into `di-effect-data`                                                                            |
| `di-effect-data (distributed)`            | fold into `di-effect-data`                                                                            |
| `di-effect-orchestration (events)`        | split across `di-effect-orchestration`, `di-effect-contracts`, and `di-effect-adapters`               |
| `di-effect-orchestration (reactive)`      | fold into `di-effect-orchestration`                                                                   |
| `di-effect-orchestration (saga)`          | fold into `di-effect-orchestration`                                                                   |
| `di-effect-orchestration (streaming)`     | split across `di-effect-orchestration` and `di-effect-adapters`                                       |
| `di-effect-stdlib (serialization)`        | fold into `di-effect-stdlib`                                                                          |
| `di-effect-stdlib (sys_)`                 | fold into `di-effect-stdlib`                                                                          |
| `di-effect-stdlib (text)`                 | fold into `di-effect-stdlib`                                                                          |
| `di-effect-stdlib (validators)`           | fold into `di-effect-stdlib` or `di-effect-contracts` by ownership                                    |
| `di-effect-core (dissolved)`              | dissolve into `di-effect-core`, `di-effect-stdlib`, `di-effect-observability`, and adapters           |
| `di-effect-db`                            | dissolve staging host into `di-effect-adapters`                                                       |
| `di-effect-cloud`                         | dissolve staging host into `di-effect-adapters`                                                       |
| `di-effect-cli`                           | dissolve staging host into `di-effect-core (runtime.invocation)`                                      |
| `di-effect-core (runtime.invocation.api)` | dissolve staging host into `di-effect-core (runtime.invocation)` or `di-effect-adapters` by ownership |
| `di-effect-core (runtime.invocation.web)` | dissolve staging host into `di-effect-core (runtime.invocation)` or `di-effect-adapters` by ownership |

---

## Extension Modes Beyond Plugins And Optional Dependencies

The repository should treat extension as a small set of first-class modes, in this order:

### 1. Contract Extension

Add or refine a declaration without immediately adding a runtime provider.

Examples:

- OpenSpec capability/schema evolution
- metadata registry entries
- MCP assembly/catalog declarations
- pipeline or manifest schemas

### 2. Adapter Extension

Add a new provider implementation behind an existing contract.

Examples:

- new cloud/storage/database connector
- new orchestrator export backend
- new AI provider binding
- new observability backend adapter

### 3. Surface Extension

Expose existing capability through a new invocation surface.

Examples:

- MCP server surface
- CLI command surface
- API or web endpoint surface

### 4. Worker Extension

Add a new remote or asynchronous execution path that still consumes the same contracts.

Examples:

- Temporal activities and workflows
- scheduler-triggered background execution

### 5. Artifact Extension

Ship or load extensions as external artifacts instead of Python import-time coupling.

Examples:

- OCI-distributed adapter bundles
- WebAssembly components for sandboxed execution

### 6. Policy Extension

Change runtime behavior by changing evaluation data or provider selection rather than branching the
call graph directly.

Examples:

- feature-gated rollout
- provider selection policy
- environment-specific runtime behavior selection

### 7. In-Process Hook/Plugin Extension

Only use hooks/plugins when the extension must execute inside the same process and same semantic
transaction boundary.

Plugins are therefore the narrowest extension tool, not the default one.

---

## Migration Policy

### Wave 1 - Create Contract Host

- create `di-effect-contracts`
- move declarative models and registries out of `data`, `governance`, and `tooling`

### Wave 2 - Narrow Foundation

- narrow `di-effect-core` to kernel semantics
- absorb generic support modules into `di-effect-stdlib`

### Wave 3 - Collapse Data Residue

- merge `dataeng`, `dataframe`, and `distributed` into `data`

### Wave 4 - Dissolve Perf Residue

- remove `di-effect-core (dissolved)` as a package
- redistribute by ontology

### Wave 5 - Separate Governance, Operations, And Surface

- move task/worktree/chronicle semantics into `governance`
- keep only automation in `tooling`
- move CLI/MCP/API/web invocation surfaces into `surface`

### Wave 6 - Converge Provider Bindings

- move provider-specific code into `adapters`
- keep capability packages provider-neutral wherever possible

### Current-State Rule

Until the target packages physically exist, the current package metadata policy remains the live
machine SSOT for actual package names and fold targets. This ADR defines the target ontology and the
destructive migration direction.

---

## Rationale

### Why This Is More Elegant

This design uses fewer true ontologies than the current repository while increasing expressive
power:

- `contracts` absorbs scattered declaration truth
- `adapters` absorbs vendor churn
- `surface` absorbs invocation protocols
- `governance` absorbs self-evolution semantics

That prevents `data`, `core`, and `tooling` from becoming perpetual dumping grounds.

### Why Not Keep Splitting By Technology Family

`db`, `cloud`, `api`, `web`, `events`, `stream`, and similar historical names describe technology
families, not canonical semantic ownership. They are projections of adapter or surface concerns.

### Why A New `contracts` Package Is Worth It

Without a contracts host, every capability package keeps re-embedding its own registries, schemas,
and manifests. That is the root cause of repeated duplication and broken SSOT.

---

## Impact Assessment

### Advantages

- package array becomes MECE at the ontology level
- large junk-drawer packages get a forced narrowing path
- extension strategy becomes richer and more modern than `plugin + optional`
- provider churn stops polluting capability and governance roots
- repository self-governance gets a clear semantic home

### Risks and Mitigations

| Risk                                                  | Impact            | Level  | Mitigation                                                                     |
| ----------------------------------------------------- | ----------------- | ------ | ------------------------------------------------------------------------------ |
| migration is more destructive than ADR-040            | short-term churn  | High   | keep current-state machine SSOT while landing waves in order                   |
| new `contracts` host becomes a second junk drawer     | declaration drift | Medium | allow only immutable schemas, registries, manifests, and typed contract models |
| `surface` and `adapters` are created too mechanically | mixed ownership   | Medium | classify by invocation vs backend-provider ownership before moving modules     |

---

## Alternatives

| Option                                                   | Assessment                                                            | Conclusion  |
| -------------------------------------------------------- | --------------------------------------------------------------------- | ----------- |
| keep current package array after ADR-040 only            | removes thin residue but preserves overloaded hosts                   | Not adopted |
| split large packages into many technology-named packages | repeats historical fragmentation in a cleaner shape only              | Not adopted |
| keep plugins and extras as the main extension path       | too narrow; does not cover contracts, surfaces, workers, or artifacts | Not adopted |

---

## References

- [ADR-020](adr-020-enterprise-architecture.md): Enterprise Architecture and Ecosystem Layout
- [ADR-038](adr-038-repo-ontology-and-projection-control-plane.md): Repo Ontology and Projection Control Plane
- [ADR-039](adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md): Unified Subject-Transition Kernel and Docker-First Local Persistence
- [ADR-040](adr-040-package-topology-and-canonical-host-convergence.md): Current-State Package Topology and Canonical Host Convergence
- [Tao](../../../system/tao.md)

---

## Version History

| Version | Date       | Change                                                                                  |
| ------- | ---------- | --------------------------------------------------------------------------------------- |
| 1.0     | 2026-04-11 | Initial first-principles package ontology and extension mode redesign                   |
| 1.1     | 2026-04-11 | Reframe the package ontology as dual-track (`system` + `capability`) plus shared shells |
