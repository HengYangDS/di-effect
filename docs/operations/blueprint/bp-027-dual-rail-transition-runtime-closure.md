---
Status: active
Date: 2026-05-15
---

# Dual-Rail Transition Runtime Closure

- **Status**: Active
- **Last Updated**: 2026-05-15
- **Reference map**: [Blueprint Index](README.md)

## Fact Boundary

This blueprint is current-LTS truth for the `dev` line after kernel-convergence was merged. It
absorbs the useful target direction as governed architecture discipline, but keeps Python 3.12+
compatibility and does not claim Python 3.12-only package topology or downstream data-engine
support.

The current supported product shape is:

```text
Declare -> Compile -> Run -> Prove -> Evolve
```

The internal chain is:

```text
subject/profile -> contract -> transition plan -> runtime workcell -> evidence -> chronicle
```

Governance and capability are two rails over this same chain. Governance profiles can target this
repo or external projects. Capability profiles as of 2026-05-15 use the real data/orchestration
planning path and local proof/evidence closure; provider execution remains downstream.

## Current LTS Runtime Contract

`di-effect repo transition run --effect-level apply --filesystem-runtime` is the current apply
closure. It intentionally means only:

1. run explicit proof commands from the profile;
1. write local proof result JSON;
1. write local evidence bundle JSON;
1. write local Chronicle-ready event JSON;
1. write local outcome projection JSON.

It does not mean provider execution, provider persistence, rollback, block/auto mode, or mutation.
Those remain unsupported until a follow-up gate lands tested adapters and coordination safety.

## Unified Workcell

Every successful transition run now exposes a `transition_workcell` projection. That is the compact
consumption object for humans, agents, MCP, and future UI surfaces. It includes:

1. rail, pack, profile, mode, effect level, and runtime closure;
1. subject and contract refs;
1. plan/run/outcome status;
1. proof set and evidence refs;
1. Chronicle event;
1. explicit provider, evidence, chronicle, projection, and mutation semantics.

This is the low-token handoff object. Agents should prefer it before loading full plan/run/outcome
payloads.

## Quant Data Platform Position

The `quant-data-platform` scenario is a capability profile over the current data pipeline pack. It
supports local proof/evidence closure through real data/orchestration runtime-plan tests. It does
not execute DolphinDB, SeaTunnel, OpenMetadata, OpenLineage, or any target data engine in current
LTS.

Target engines stay behind future provider adapters. The current proof obligation is to keep the
capability declaration, transition contract, runtime plan, evidence bundle, and Chronicle event
coherent before introducing target execution.

## Agentic Coordination Position

Agentic programming is transition coordination, not unbounded context loading. The active
coordination carrier must stay a bounded hotset. Older, resolved, or stale detail belongs in
Chronicle/runtime archive refs, not in the active prompt surface.

The current sync-state brief ranks escalated and reclaimable actions first and emits a short
`attention.next_action`. Agents should use that as the L0 coordination surface, then load only the
specific refs needed for the next step.

## Terminal Route

1. Current LTS: explicit local apply closure, transition workcell, bounded coordination brief.
1. Next LTS: adapter contracts for safe provider execution, still no mutation by default.
1. Mutation gate: only after dirty-peer preflight, closeout discipline, rollback boundaries, and
   provider-specific proof are tested.
1. Capability expansion: add provider adapters behind the same workcell and evidence contract.
1. Superseded planning corpus/P312 gate: only after compatibility-base retirement is explicitly approved and
   current-LTS proof remains reproducible.

The invariant is simple: every new rail, provider, or agent surface must lower into the same
transition workcell and prove itself through evidence plus Chronicle before it becomes authority.
