# Claim-Centric Living System Blueprint

- **Status**: Active
- **Last Updated**: 2026-03-27

## Purpose

Persist the final target design and migration route for the repository-wide living system before
destructive implementation begins.

This blueprint exists for session durability, authority continuity, and execution recovery. It
defines the semantic kernel, bounded-context collaboration model, and destructive migration route
that compresses the current distributed governance surfaces into one claim-centric system.

---

## Scope

In scope:

1. The final semantic kernel for repository truth, proof, projection, exception, and transition
   handling.

1. The token-aware collaboration model for one human, many humans, one agent, and many agents.
1. The destructive migration route from the current repository state to the target living system.
1. The acceptance criteria, thought experiments, and telemetry required to prove the target system
   works.

Out of scope:

1. Immediate deletion of existing owner truths such as
   [`openspec/specs/`](../../../openspec/specs/README.md),
   [`docs/adr/accepted/`](../../adr/accepted/), or [`docs/dec/accepted/`](../../dec/accepted/).

1. Replacing local owner semantics with a giant central metadata dump.
1. Treating generated capsules, generated graphs, or generated indexes as canonical truth.

---

## Final Axioms

1. Verified truth with minimum authority and bounded context.
1. One verified claim, one canonical owner, one executable proof chain.
1. Paths are addresses, not identity.
1. Generated views are disposable and must be regenerated from canonical sources.
1. Exceptions are explicit, bounded, owned, and expiring.
1. Accepted transitions must not increase kernel entropy or required context.

Compressed form:

```text
Repository = Local Truth + Claim Graph + Resolver + Proof Closure + Projection Pipeline + Evolve Loop
```

Optimization target:

```text
Minimize H_kernel
Minimize T_required
```

Where:

- `H_kernel` = duplicate authority + unresolved claims + overlapping ownership + unbounded
  exceptions + unproven normative change + semantically independent hand-maintained projections

- `T_required` = minimum context tokens required for a human or agent to act safely

For every accepted transition:

```text
Delta(H_kernel) <= 0
Delta(T_required) <= 0
```

---

## Kernel Laws

### Stable Claim Law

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

---

## Kernel Types

The kernel needs only these semantic types:

- `Claim`
- `Authority`
- `ProofSet`
- `Projection`
- `Exception`
- `Transition`
- `ApprovalDomain`
- `Lease`
- `Capsule`

Paths, files, directories, commands, and runtime logs are indexes or realizations, not primary
semantic truth.

---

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
1. [`var/system/`](../../../var/system/) is runtime coordination and telemetry only.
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

## Collaboration Model

### Single Agent

Load the boot capsule, resolve the task, fetch the required task and claim capsules, mutate owner
truth or realization only, run proof closure, derive projections, verify, and archive.

### Multiple Agents

One coordinator resolves and slices work by claim. Each worker receives only the task capsule plus
the required claim capsules, acquires a lease, performs the change, and publishes a structured
handoff capsule instead of replaying raw discussion history.

### Single Human Plus Agents

The human reviews decision summary, task capsule, and proof capsule. Agents execute, derive, and
prepare closure. The human approves only at explicit approval-domain boundaries.

### Multiple Humans Plus Multiple Agents

Approval authority and execution authority are modeled separately. Humans own approval domains.
Agents own execution slots. Structured handoff and leases replace informal state sharing.

---

## Runtime Coordination Rules

1. Lease Rule: only one actor may actively mutate one task slice at a time.
1. Structured Handoff Rule: handoff must use capsules, not raw transcript replay, as the source of
   correctness.

1. Approval Edge Rule: execution authority and approval authority are separate explicit graph edges.

---

## Capsule System

Five capsule kinds are sufficient:

| Capsule   | Purpose                                                           | Default Token Budget |
| --------- | ----------------------------------------------------------------- | -------------------- |
| `boot`    | safe startup context                                              | `<= 400`             |
| `claim`   | owner, proof, projection, exception closure for one claim cluster | `<= 800`             |
| `task`    | exact work slice and required closure                             | `<= 600`             |
| `proof`   | bounded proof summary and evidence references                     | `<= 400`             |
| `handoff` | structured transfer between actors                                | `<= 300`             |

Rules:

1. Capsules are generated, not hand-maintained.
1. Deep fetch is opt-in only.
1. No actor should need repo-wide search before capsule resolution.

---

## Current Repository Mapping

### Local Owner Truths To Keep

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

---

## Destructive Migration Route

### Phase 0: Freeze

Stop semantic sprawl.

Actions:

1. Freeze new top-level governance surfaces.
1. Forbid new hand-maintained projections unless explicitly approved.
1. Forbid new exception locations outside the planned central registry.
1. Declare [`system/`](../../../system/) as the future kernel root.

Exit criteria:

1. No new parallel semantic surfaces are introduced.

### Phase 1: Install The Kernel

Add the semantic center without deleting current owner truth.

Actions:

1. Create [`system/charter.md`](../../../system/charter.md).
1. Create [`system/kernel.schema.json`](../../../system/kernel.schema.json).
1. Create [`system/profile.toml`](../../../system/profile.toml).
1. Create [`system/exceptions.toml`](../../../system/exceptions.toml).
1. Generate `system/generated/graph.json`.
1. Add capsule generators.
1. Add a resolver library under the current repo tooling host.
1. Add a universal verification wrapper.

Exit criteria:

1. Boot capsule and graph can be generated.
1. At least one core domain resolves end-to-end.

### Phase 2: Bootstrap High-Value Claims

Map the highest-value domains first.

First claim clusters:

1. OpenSpec change lifecycle
1. OpenSpec validation and routing
1. Agent entry and workflow surfaces
1. Repo ontology and projections
1. Execution boundary governance
1. Document registry governance
1. Format and baseline governance

Exit criteria:

1. These domains resolve from path to owner to proof to projection in one hop.

### Phase 3: Attach Proof Leaves

Convert major `check_*` scripts into claim-attached proof sets.

Exit criteria:

1. Every high-value proof leaf belongs to one claim or one tightly scoped claim cluster.

### Phase 4: Attach Projection Leaves

Convert major `sync_*` and generators into declared projections with provenance.

Exit criteria:

1. Projections have declared source claims and are reproducible.

### Phase 5: Introduce The Universal Gate

Enforce:

1. every changed path resolves
1. every claim has one owner
1. owner-truth changes trigger proof closure
1. derived outputs cannot drift
1. exceptions exist only in one registry and always have sunset

Exit criteria:

1. Graph validity becomes a merge gate.

### Phase 6: Introduce Capsules And Structured Handoff

Generate boot, claim, task, proof, and handoff capsules. Add leases and structured handoff runtime
under [`var/system/`](../../../var/system/).

Exit criteria:

1. One actor can operate from boot plus task plus claim capsules only.
1. Multi-actor work can proceed via leases and handoff capsules.

### Phase 7: Delete Duplicate Views

Delete or demote:

1. duplicate route summaries
1. manual inventories that only mirror graph edges
1. duplicate index metadata
1. waiver residue outside the exception registry
1. empty baselines and zero-debt placeholder shells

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

## Acceptance Criteria

Semantic:

1. `100%` of governed changed paths resolve to exactly one claim.
1. `0` active multi-owner claims.
1. `0` semantically independent generated outputs.
1. `0` valid exceptions outside the central registry.

Operational:

1. Any standard task can be executed safely from boot capsule plus one task capsule plus required
   claim capsules.

1. Proof closure is deterministic for a given changed path set.
1. Projections are reproducible and disposable.

Context:

1. Median safe-action context remains within bounded capsule budgets.
1. Raw repo-wide search is no longer the default action path.
1. Repeated deep fetch decreases over time.

Collaboration:

1. Single-agent and multi-agent flows use the same graph and same claims.
1. Human review and agent execution use the same closure model.
1. Handoff does not depend on replaying long conversation history.

Evolution:

1. Authority count decreases over time.
1. Exception half-life decreases over time.
1. Manual projection count decreases over time.
1. Accepted transitions do not increase `H_kernel` or `T_required`.

---

## Thought Experiment Set

This blueprint is only credible if the target system survives these thought experiments:

1. path relocation without claim identity change
1. proof runner swap without semantic change
1. package split without kernel mutation
1. projection deletion followed by exact regeneration
1. exception expiry with blocking enforcement
1. historical archive import without current-truth pollution
1. new actor cold boot from boot capsule and graph only
1. new domain addition through profile growth only

If one of these thought experiments fails, the kernel is still too weak or too specific.

---

## Immediate Execution Order

Before any destructive implementation:

1. persist this blueprint
1. define the kernel schema
1. define the profile and exception registry shape
1. generate the first graph
1. prove one end-to-end claim path
1. only then begin deletion and demotion

This ordering is mandatory because session-local reasoning is not durable authority.
