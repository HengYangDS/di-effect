---
Status: active
Date: 2026-06-08
---

# Package Topology Core Convergence

- **Status**: Active
- **Last Updated**: 2026-06-08
- **Reference map**: [Blueprint Index](README.md)
- **Terminal authority**:
  [BP-035 Terminal Architecture Canonical
  Blueprint](bp-035-terminal-architecture-canonical-blueprint.md)
- **Runtime substrate**:
  [BP-036 Event Bus Runtime Substrate Adoption][runbook-bp-036-event-bus-runtime-substrate-adoption]

## Purpose

This blueprint fixes how physical packages converge toward the repository DI-Effect kernel grammar
without a broad move-only rewrite.

The ruling is:

```text
Package topology is a derived shell.
Core DI-Effect grammar is the implementation substrate.
New packages, wrappers, and moves are admitted only when they delete a parallel dialect.
```

---

## First Principles

1. `di-effect-core` owns the execution grammar: `Result`, `Effect`, `Computation`, injector,
   `Clock`, and `EventBus`.
1. Contracts and IR own portable meaning; handlers and frameworks own mechanisms.
1. A package name is not a semantic proof. It is only a placement of an already-owned subject.
1. A topology change that does not remove duplication, split authority, or a local execution dialect
   is not convergence.
1. New packages are more expensive than new modules. New modules are more expensive than moving a
   function to the existing owner. Existing owner reuse is the default.
1. Forwarding packages, alias shells, and compatibility wrappers are not acceptable as terminal
   migration tools.

---

## Current Physical Role Matrix

| Current package           | Terminal role                                                                | Must not own                                                            |
| ------------------------- | ---------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `di-effect-core`          | execution substrate, `Result`, `Effect`, `Computation`, injector, clock, bus | repo governance, provider clients, command flows, capability semantics  |
| `di-effect-contracts`     | provider-neutral contracts, IR schemas, envelopes, role membrane records     | runtime execution, provider calls, parser behavior                      |
| `di-effect-governance`    | subject, transition, evidence, Chronicle, policy meaning                     | generic automation mechanics or provider execution                      |
| `di-effect-data`          | data and quant capability contracts, IR builders, publication contracts      | generic runtime substrate, warehouse truth, provider-specific ownership |
| `di-effect-orchestration` | orchestration contracts, execution bindings, worker-domain mechanisms        | governance truth, scheduler-native workflow authority                   |
| `di-effect-adapters`      | provider payload translation, SDK clients, effect handlers                   | subject meaning, contract authority, runtime grammar                    |
| `di-effect-surface`       | CLI/MCP/API/human-agent invocation shapes and generated bounded context      | semantic decisions, provider payloads, hidden agent memory              |
| `di-effect-cli`           | public command parser and command-plane composition                          | business logic that should live in owner packages or effect programs    |
| `di-effect-tooling`       | generation, docs operations, package checks, local automation mechanisms     | governance semantics, capability semantics, policy truth                |
| `di-effect-observability` | telemetry, lineage, metrics, and operations projections                      | evidence judgment or Chronicle acceptance                               |
| `di-effect-security`      | security checks, boundaries, and policy projections                          | generic policy ownership outside repo-owned contracts                   |
| `di-effect-ai`            | AI and agent projections below `RolePlanIR`, capsules, and MCP boundaries    | task authority, hidden memory, subject ownership                        |
| `di-effect-test`          | proof helpers and fixtures                                                   | production semantics or runtime behavior                                |
| `di-effect-stdlib`        | repo-approved utility mechanisms                                             | semantic subjects or compatibility-era package authority                |

This matrix is not permission to move everything at once. It is the placement test for each governed
slice.

---

## Implementation Grammar

Every touched terminal implementation path should lower through:

```text
declaration
  -> normalized artifact or typed contract
  -> typed IR
  -> pure function, Computation, or EffectProgram
  -> injected handler environment
  -> Result
  -> EventBus
  -> EvidenceBundle
  -> ChronicleFact
```

Package-specific interpretation:

| Surface        | Allowed code shape                                                 |
| -------------- | ------------------------------------------------------------------ |
| parser surface | parse arguments, validate shell shape, call owner runtime API      |
| owner package  | pure/effectful semantic program, contracts, IR, Result failures    |
| adapter        | translate owner artifact or IR to provider payload or SDK call     |
| tooling        | generate, check, project, format, or automate owner artifacts      |
| observability  | project events, traces, metrics, and lineage from bounded payloads |
| tests          | prove owner contracts, parity, deletion, and negative boundaries   |

Governance is not exempt. Governance runtime code should be implemented as DI-Effect programs that
receive `Clock`, `EventBus`, stores, scanners, evidence writers, and projection writers through an
injected environment. Parser commands, DocOS tools, provider adapters, and filesystem helpers may
initiate governance, but they do not own governance meaning.

---

## Migration Gate

A package topology or style migration is valid only when it provides:

1. subject id and semantic owner package;
1. source package and target package;
1. contract or IR owner;
1. `Computation` or `EffectProgram` boundary when behavior is runtime behavior;
1. injected handler environment, including `Clock` and `EventBus` when runtime semantics emit time
   or events;
1. evidence and Chronicle boundary when the slice changes governed behavior;
1. import-boundary and package metadata update;
1. deletion target for the old module, helper, command-local dialect, wrapper, or alias;
1. proof command and negative boundary test; and
1. fallback or rollback path.

Moving files without this record is churn. Adding an abstraction without a deletion target is entity
growth, not simplification.

---

## Preferred Migration Order

| Order | Slice                                             | Why first                                                      |
| ----: | ------------------------------------------------- | -------------------------------------------------------------- |
|     1 | subject cards for packages and major runtime APIs | gives humans and agents a bounded owner map                    |
|     2 | style audit records                               | classifies pure core, effect program, handler, projection debt |
|     3 | Rail A governance runtime pilot                   | proves governance can consume core `Clock` and `EventBus`      |
|     4 | Rail B capability pilot                           | proves data/quant path uses the same grammar                   |
|     5 | parser-shell thinning                             | deletes command-local semantic dialects                        |
|     6 | adapter membrane cleanup                          | deletes provider payload leakage                               |
|     7 | package moves                                     | only after owner, proof, and deletion are known                |
|     8 | package split or merge                            | only when repeated moves prove a stable boundary               |

The order is intentionally conservative. A physical package split before style audit and deletion
proof will likely create more surface area for agents and maintainers.

---

## Rejection Tests

Reject a proposed package or module change when any of these are true:

1. it creates a new package only because a term sounds architecturally clean;
1. it leaves the old import path alive as a forwarding wrapper;
1. it moves parser code and semantic code together;
1. it puts provider clients in contracts or core;
1. it puts governance decisions in tooling, CLI, surface, adapters, or observability;
1. it puts capability contracts behind warehouse, lakehouse, model registry, or broker payloads;
1. it introduces a second event bus, clock, result, effect, dependency, or config authority;
1. it improves a directory name but does not delete a duplicated concept; or
1. it makes agents search more files instead of consuming a smaller generated subject card.

---

## Closeout Definition

Phase-level package topology convergence is closed only when a slice can show:

1. fewer active semantic owners for the subject;
1. fewer direct provider or parser dependencies in semantic code;
1. fewer alias or forwarding surfaces;
1. an explicit import-boundary and package metadata proof;
1. an effect/event/clock proof for runtime behavior; and
1. an agent-facing owner artifact that makes the next edit easier to localize.

The repository should prefer a smaller, proven owner graph over a visually neat package tree that
retains multiple execution grammars.

[runbook-bp-036-event-bus-runtime-substrate-adoption]: bp-036-event-bus-runtime-substrate-adoption.md
