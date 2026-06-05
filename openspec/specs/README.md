# Specs

Capability specifications are organized as current-truth behavioral surfaces. Each live top-level
capability owns exactly one normative `spec.md` at `openspec/specs/<capability>/spec.md`.

---

## Structure

```text
openspec/specs/
├── README.md                  # This file
├── families.toml              # Shared capability family catalog
├── template.md                # Capability spec template
├── change-lifecycle/
│   ├── capability.toml
│   └── spec.md
├── taxonomy-governance/
│   ├── capability.toml
│   └── spec.md
├── official-surface-reuse/
│   ├── capability.toml
│   └── spec.md
├── ...
└── openspec-validation/
    ├── capability.toml
    └── spec.md
```

---

## Official Baseline

- Current truth lives only at [`openspec/specs/`](./) `<capability>/spec.md`.
- There is no `active/` or `archive/` split under [`openspec/specs/`](./).
- Active and archived state belong to change folders under
  [`openspec/changes/`](../changes/README.md).
- Official OpenSpec organizes specs directly by capability. This repository follows that model
  directly: one live capability equals one live spec file owner.
- Optional `design.md` files may live beside a capability spec when extra implementation or
  migration context helps, but they are supporting docs only. `spec.md` remains the only normative
  requirements surface.

---

## Direct Capability Model

This repository keeps ownership single-layered:

- A live requirement belongs to exactly one live capability.
- The containing `openspec/specs/<capability>/spec.md` path is the normative owner.
- The sibling `capability.toml` may publish routing metadata and owner tuples, but it never becomes
  a second owner layer.
- If work spans multiple independent capability invariants, split it into multiple changes or
  separately classified change units.
- Dynamic context such as lifecycle stage, semantic surface, execution packaging, authority layer,
  or consumer belongs in proposal facets, not in the owner tree; active proposal capability bullets
  must satisfy the tracked dynamic facet coverage policy.
- A new capability is justified only when the owner object, primary invariant, or authoritative
  semantic layer changes. Facet-only variation stays inside the existing capability.
- Archived history interpretation stays in the derived layer only. Routing evidence may classify
  unresolved historical entries, but it must not rewrite them into live ownership.

The former broad concern buckets (`governance`, `architecture`, `agentic`, `quality`) may still be
used in docs as navigation groupings, but they are not capability owners.

Tracked routing metadata lives in the shared family catalog
[`openspec/specs/families.toml`](families.toml) and each sibling capability profile under
[`openspec/specs/`](./) (`openspec/specs/<capability>/capability.toml`).

---

## Live Capability Overview

The table below is a derived projection of the live capability specs under [`openspec/specs/`](./)
(`openspec/specs/<capability>/spec.md`). Edit the live specs first, then refresh this block with
`di-effect repo openspec taxonomy sync`.

<!-- BEGIN GENERATED: openspec-taxonomy-overview -->

### Family Catalog

| Family            | Description                                                                                                    | Capabilities                                                                                                                            |
| ----------------- | -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| `agent-surfaces`  | Capabilities that govern neutral agent entrypoints, shared skills, and coordination surfaces.                  | `agent-surface-contracts`, `control-plane-coordination`                                                                                 |
| `architecture`    | Capabilities that govern static structure, package boundaries, and modeling surfaces.                          | `agent-telemetry`, `architecture-modeling`, `kernel`, `layer-direction`, `package-isolation`, `pipeline-ir`, `repo-ontology-governance` |
| `data-platform`   | Capabilities that govern data modeling, fusion, CDC, and consistency across sources.                           | `data-platform`                                                                                                                         |
| `interop`         | Capabilities that govern provider and bridge contracts between repository truth and external tooling.          | `mcp-bridge-contracts`, `mcp-configuration-governance`, `provider-boundaries`                                                           |
| `ir`              | Capabilities that govern Intermediate Representation structure, hashing, and cross-language consistency.       | `ir-governance`                                                                                                                         |
| `proof`           | Capabilities that govern proof thresholds, proof lanes, and retained evidence.                                 | `evidence-thresholds`, `proof-baseline`, `proof-lane-execution`                                                                         |
| `repo-governance` | Capabilities that govern repository defaults, document lifecycle, and other current-truth governance surfaces. | `defaults-governance`, `document-lifecycle`, `output-governance`                                                                        |
| `runtime`         | Capabilities that govern runtime loading, readiness, and scheduled execution behavior.                         | `runtime-boundary-loading`, `runtime-readiness`, `schedule-maintenance`                                                                 |
| `spec-governance` | Capabilities that govern OpenSpec lifecycle authority, topology, and validation.                               | `change-lifecycle`, `official-surface-reuse`, `openspec-validation`, `taxonomy-governance`                                              |

### Coordinate Model

Taxonomy coordinates classify derived routing and review context. They do not replace live
`openspec/specs/<capability>/spec.md` ownership or sibling `capability.toml` metadata.

| Axis              | Meaning                                                                                             |
| ----------------- | --------------------------------------------------------------------------------------------------- |
| `subject_kind`    | Governed object class such as capability pack, governance gate, or design-prep residual.            |
| `rail`            | Shared-kernel rail such as governance, capability, coordination, or proof.                          |
| `lifecycle_stage` | Current transition posture such as authoring, validation, current-LTS landed, or deferred post-LTS. |
| `evidence_state`  | Proof, evidence, Chronicle, or deferred-ledger state used for safe continuation.                    |

### Capability Catalog

| Capability                     | Family            | Owner Object                      | Primary Invariant                                                         | Purpose                                                                                                                                                                                                                                                                                                                                                                                                                              |
| ------------------------------ | ----------------- | --------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `agent-surface-contracts`      | `agent-surfaces`  | `repo-agent-entrypoints`          | backend-neutral repository agent surface contract                         | Backend-neutral repository agent entrypoints, shared workflow skills, canonical skill interfaces, and neutral agent defaults.                                                                                                                                                                                                                                                                                                        |
| `agent-telemetry`              | `architecture`    | `agent-coordination`              | standardized agent heartbeats and observability streams                   | Standardize agent liveness and observability signals to ensure reliable coordination in multi-agent environments.                                                                                                                                                                                                                                                                                                                    |
| `architecture-modeling`        | `architecture`    | `architecture-model-sources`      | model ownership and modeling truth                                        | Architecture model ownership and modeling-tool truth surfaces.                                                                                                                                                                                                                                                                                                                                                                       |
| `change-lifecycle`             | `spec-governance` | `openspec-change-folders`         | change state transition and active-to-archive semantics                   | OpenSpec change lifecycle semantics: when a change is required, where active work lives, how tasks stay change-local, and when archive becomes authoritative.                                                                                                                                                                                                                                                                        |
| `control-plane-coordination`   | `agent-surfaces`  | `multi-agent-control-plane-state` | coordination state and mastership                                         | Multi-agent coordination state, lease isolation, and master-provider rules.                                                                                                                                                                                                                                                                                                                                                          |
| `data-platform`                | `data-platform`   | `data-domain-modeling`            | current LTS data and quant semantics before downstream backend projection | Current data-platform behavior for point-in-time recovery, multi-source fusion, capability-pack authoring, quant profile planning, and local evidence boundaries. This capability owns the repo-local data and quant semantics that are current on the Python 3.12 epoch line, while target engines, provider execution, metadata portals, schedulers, and P312-only backends remain downstream or deferred until separately proven. |
| `defaults-governance`          | `repo-governance` | `tracked-default-sources`         | defaults precedence and tracked override policy                           | Tracked defaults source-of-truth order and override policy for repository tooling.                                                                                                                                                                                                                                                                                                                                                   |
| `document-lifecycle`           | `repo-governance` | `governed-documents`              | document freshness, naming, and authored-content integrity                | Lifecycle, freshness, status, naming scope, and authored-content integrity for governed documents.                                                                                                                                                                                                                                                                                                                                   |
| `evidence-thresholds`          | `proof`           | `retained-proof-artifacts`        | evidence visibility and retention threshold                               | Evidence visibility, retained drill artifacts, and completeness thresholds.                                                                                                                                                                                                                                                                                                                                                          |
| `ir-governance`                | `ir`              | `ir-structure-hashing`            | bit-identical IR canonicalization and cross-language digest consistency   | Intermediate Representation governance for deterministic canonicalization, hashing parity, and cross-language consistency. This capability owns IR structure and digest truth so Python and Rust implementations can be checked against the same semantic contract without moving ownership into provider runtimes.                                                                                                                  |
| `kernel`                       | `architecture`    | `repo-kernel`                     | packages.di-effect-tooling and unified repository kernel                  | Establish a package-first core where the `di-effect-core` and `di-effect-tooling` packages provide the authoritative bootstrap and execution environment, while the bare-repo bootstrap plane stays thin and bootstrap-safe.                                                                                                                                                                                                         |
| `layer-direction`              | `architecture`    | `layer-dependency-graph`          | allowed dependency direction                                              | Static layer direction and allowed dependency edges.                                                                                                                                                                                                                                                                                                                                                                                 |
| `mcp-bridge-contracts`         | `interop`         | `openspec-mcp-bridge`             | thin CLI-delegated bridge behavior                                        | Thin CLI-backed MCP bridge behavior and the proof contract that verifies the bridge through the real OpenSpec surface.                                                                                                                                                                                                                                                                                                               |
| `mcp-configuration-governance` | `interop`         | `tracked-mcp-configuration-model` | declarative MCP composition and target-export governance                  | Tracked governance for MCP configuration composition, target adaptation, and export selection.                                                                                                                                                                                                                                                                                                                                       |
| `official-surface-reuse`       | `spec-governance` | `openspec-lifecycle-authority`    | official OpenSpec semantic authority                                      | Official OpenSpec CLI, schema, and template surfaces remain the lifecycle semantics authority while repo-local lifecycle extensions stay additive.                                                                                                                                                                                                                                                                                   |
| `openspec-validation`          | `spec-governance` | `repo-openspec-validation-layer`  | repo-local validation over live OpenSpec truth                            | Repo-local OpenSpec validation, delta parsing, taxonomy overview sync, and routing evidence rules.                                                                                                                                                                                                                                                                                                                                   |
| `output-governance`            | `repo-governance` | `governed-output-surfaces`        | canonical human-and-agent report structure                                | Canonical human-and-agent report structure for governed multi-line output surfaces.                                                                                                                                                                                                                                                                                                                                                  |
| `package-isolation`            | `architecture`    | `package-boundary-contracts`      | package isolation and allowed package shape                               | Package shape, package boundaries, and isolated dependency contracts.                                                                                                                                                                                                                                                                                                                                                                |
| `pipeline-ir`                  | `architecture`    | `data-ir`                         | engine-agnostic pipeline IR lowering before backend-specific projection   | Pipeline intermediate representation and compiled orchestration semantics. This capability owns the engine-agnostic path from authored pipeline definitions through deterministic IR, audit envelopes, compiled sources, adapter projections, and evidence links before any backend-specific payload or external orchestrator becomes involved.                                                                                      |
| `proof-baseline`               | `proof`           | `baseline-proof-gates`            | minimum proof thresholds                                                  | Baseline proof requirements such as tests, lint, builds, and coverage.                                                                                                                                                                                                                                                                                                                                                               |
| `proof-lane-execution`         | `proof`           | `proof-lane-composition`          | how proof lanes execute and compose                                       | How proof lanes execute safely, batch work, and verify end-to-end operational flows.                                                                                                                                                                                                                                                                                                                                                 |
| `provider-boundaries`          | `interop`         | `provider-adapter-boundaries`     | provider isolation across neutral ports                                   | Provider adapter boundary contracts across neutral ports.                                                                                                                                                                                                                                                                                                                                                                            |
| `repo-ontology-governance`     | `architecture`    | `repo-ontology-control-plane`     | typed repo asset identity and canonical plane mapping                     | Tracked governance for repo-wide asset identity, canonical plane mapping, and ontology ownership.                                                                                                                                                                                                                                                                                                                                    |
| `runtime-boundary-loading`     | `runtime`         | `runtime-loading-patterns`        | approved runtime loading across static boundaries                         | Approved runtime loading patterns used to preserve static architecture boundaries.                                                                                                                                                                                                                                                                                                                                                   |
| `runtime-readiness`            | `runtime`         | `tool-runtime-readiness`          | runtime health and readiness controls                                     | Runtime readiness, Docker-first assumptions, and doctor or probe controls.                                                                                                                                                                                                                                                                                                                                                           |
| `schedule-maintenance`         | `runtime`         | `scheduled-runtime-operations`    | schedule and maintenance semantics                                        | Runtime schedule semantics and maintenance operations.                                                                                                                                                                                                                                                                                                                                                                               |
| `taxonomy-governance`          | `spec-governance` | `openspec-capability-topology`    | single-owner routing and topology evolution                               | OpenSpec capability topology, routing, split and merge rules, explicit boundary distinctions, and how live ownership stays MECE.                                                                                                                                                                                                                                                                                                     |

### Routing Questions

- `agent-surface-contracts`: Is the change about the root agent entrypoint, shared OpenSpec workflow
  skills, canonical skill interfaces, or backend-neutral agent defaults?
- `agent-telemetry`: Does the change involve agent liveness, pulses, or telemetry?
- `architecture-modeling`: Is the change about architecture model ownership, modeling artifacts, or
  the tool-specific truth used to render them?
- `change-lifecycle`: Is the change about when a change is required, what belongs in an active
  change folder, how tasks advance, or when archive becomes authoritative?
- `control-plane-coordination`: Is the change about how multiple agents coordinate, claim work, or
  enforce local-first worktree and remote projection rules?
- `data-platform`: Does the change alter PIT, multi-source fusion, data/quant capability profiles,
  capability-pack evidence, or target-backend support claims?
- `defaults-governance`: Is the change about where tracked defaults come from, how overrides
  resolve, or which default source is authoritative?
- `document-lifecycle`: Is the change about lifecycle, freshness, naming, or authored-content
  protection for governed documents?
- `evidence-thresholds`: Is the change about what evidence must exist, how it is retained, or how
  proof completeness is judged?
- `ir-governance`: Does this change alter IR structure, canonical serialization, digest parity, or
  Python/Rust canonicalizer behavior?
- `kernel`: Is the change about the repository core, bootstrap logic, or residue erasure?
- `layer-direction`: Is the change about which layers may depend on which other layers?
- `mcp-bridge-contracts`: Is the change about the local OpenSpec MCP bridge, its delegation to the
  CLI, or the proof that the bridge works through MCP rather than only through helpers?
- `mcp-configuration-governance`: Is the change about which tracked MCP surface owns composition,
  target adaptation, runtime policy, or explicit export selection?
- `official-surface-reuse`: Is the change about whether official OpenSpec CLI, schema, or template
  semantics remain primary and whether repo-local helpers stay additive?
- `openspec-validation`: Is the change about repository validation of OpenSpec artifacts, taxonomy
  projections, routing metadata, or other additive policy checks?
- `output-governance`: Is the change about shared multi-line report structure, rendering hierarchy,
  or additive report metadata for governed output surfaces?
- `package-isolation`: Is the change about what belongs inside a package boundary or how packages
  may depend on one another?
- `pipeline-ir`: Does the change alter PipelineSpec lowering, query IR, audit envelopes, compiled
  orchestration sources, adapter projections, or backend payload boundaries?
- `proof-baseline`: Is the change about baseline proof thresholds such as tests, lint, builds, or
  other minimum acceptance gates?
- `proof-lane-execution`: Is the change about how proof lanes batch work, choose execution paths, or
  compose end-to-end verification flows?
- `provider-boundaries`: Is the change about how provider-specific adapters stop at the neutral port
  boundary?
- `repo-ontology-governance`: Is the change about repo asset identity, canonical plane
  classification, or which control plane owns repo-wide ontology metadata?
- `runtime-boundary-loading`: Is the change about allowed runtime loading techniques used to
  preserve static architecture boundaries?
- `runtime-readiness`: Is the change about Docker-first runtime assumptions, doctor checks, probes,
  or readiness gating?
- `schedule-maintenance`: Is the change about scheduled execution behavior, maintenance windows, or
  backfill and catchup semantics?
- `taxonomy-governance`: Is the change about how live capabilities are split, merged, routed, or
  kept MECE?

### Decision Axis Catalog

| Axis               | Description                                                                                      | Allowed Values                                                                  |
| ------------------ | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------- |
| `authority`        | Which layer is authoritative for the behavior.                                                   | `official`, `repo-local`, `derived`                                             |
| `backend_boundary` | Where backend-specific responsibility starts relative to repo-owned semantic truth.              | `repo-owned-ir`, `adapter-projection`, `external-runtime`                       |
| `consumer`         | Who primarily consumes the affected behavior.                                                    | `human`, `agent`, `hybrid`                                                      |
| `execution`        | Where the relevant execution or packaging runs.                                                  | `host`, `container`                                                             |
| `lifecycle`        | Where the change pressure manifests in the OpenSpec lifecycle.                                   | `authoring`, `activation`, `implementation`, `validation`, `archive`, `runtime` |
| `support_status`   | Whether a capability claim is current LTS support, target design, or deferred post-LTS material. | `current-lts`, `target-design`, `deferred-post-lts`                             |
| `surface`          | Which semantic surface carries the change pressure.                                              | `cli`, `mcp`, `skills`, `docs`, `schema`                                        |

### Decision Axes

- `agent-surface-contracts`: `lifecycle`, `surface`, `consumer`, `authority`
- `agent-telemetry`: `lifecycle`, `surface`, `consumer`, `authority`
- `architecture-modeling`: `lifecycle`, `surface`, `consumer`, `authority`
- `change-lifecycle`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `control-plane-coordination`: `lifecycle`, `surface`, `consumer`, `authority`
- `data-platform`: `lifecycle`, `surface`, `consumer`, `support_status`
- `defaults-governance`: `lifecycle`, `surface`, `consumer`, `authority`
- `document-lifecycle`: `lifecycle`, `surface`, `consumer`, `authority`
- `evidence-thresholds`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `ir-governance`: `lifecycle`, `surface`, `authority`
- `kernel`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `layer-direction`: `lifecycle`, `surface`, `consumer`, `authority`
- `mcp-bridge-contracts`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `mcp-configuration-governance`: `lifecycle`, `surface`, `consumer`, `authority`
- `official-surface-reuse`: `lifecycle`, `surface`, `consumer`, `authority`
- `openspec-validation`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `output-governance`: `lifecycle`, `surface`, `consumer`, `authority`
- `package-isolation`: `lifecycle`, `surface`, `consumer`, `authority`
- `pipeline-ir`: `lifecycle`, `surface`, `backend_boundary`
- `proof-baseline`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `proof-lane-execution`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `provider-boundaries`: `lifecycle`, `surface`, `consumer`, `authority`
- `repo-ontology-governance`: `lifecycle`, `surface`, `consumer`, `authority`
- `runtime-boundary-loading`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `runtime-readiness`: `lifecycle`, `surface`, `execution`, `consumer`, `authority`
- `schedule-maintenance`: `lifecycle`, `surface`, `consumer`, `authority`
- `taxonomy-governance`: `lifecycle`, `surface`, `consumer`, `authority`

### Recommended Facets

- `agent-surface-contracts`: `authority=repo-local`; `consumer=agent,hybrid`;
  `lifecycle=activation,authoring,runtime,validation,archive`; `surface=skills,docs,schema,cli,mcp`
- `agent-telemetry`: `authority=repo-local`; `consumer=agent,human`;
  `lifecycle=activation,implementation,validation,runtime`; `surface=cli,docs`
- `architecture-modeling`: `authority=repo-local`; `consumer=human,hybrid`;
  `lifecycle=authoring,validation`; `surface=docs,schema,cli`
- `change-lifecycle`: `authority=official,repo-local`; `consumer=human,agent`; `execution=host`;
  `lifecycle=authoring,implementation,archive,validation`; `surface=cli,docs,schema`
- `control-plane-coordination`: `authority=repo-local`; `consumer=agent,hybrid,human`;
  `lifecycle=implementation,runtime,validation,archive`; `surface=docs,schema,cli`
- `data-platform`: `consumer=agent,human`; `lifecycle=authoring,validation,runtime,archive`;
  `support_status=current-lts,target-design,deferred-post-lts`; `surface=cli,docs,schema`
- `defaults-governance`: `authority=repo-local`; `consumer=human,hybrid`;
  `lifecycle=authoring,validation`; `surface=schema,docs`
- `document-lifecycle`: `authority=repo-local`; `consumer=human,hybrid,agent`;
  `lifecycle=authoring,validation,archive,runtime,implementation`; `surface=docs,schema,cli,skills`
- `evidence-thresholds`: `authority=repo-local`; `consumer=human,hybrid`;
  `execution=host,container`; `lifecycle=validation,runtime`; `surface=cli,mcp,docs`
- `ir-governance`: `authority=repo-local`; `lifecycle=validation,runtime,archive`; `surface=schema`
- `kernel`: `authority=repo-local`; `consumer=agent,human`; `execution=host`;
  `lifecycle=authoring,validation,runtime,implementation,archive`; `surface=cli,docs,schema`
- `layer-direction`: `authority=repo-local`; `consumer=human,hybrid,agent`;
  `lifecycle=authoring,validation,implementation`; `surface=docs,schema`
- `mcp-bridge-contracts`: `authority=official,repo-local`; `consumer=agent,hybrid`;
  `execution=host,container`; `lifecycle=runtime,validation`; `surface=mcp,cli`
- `mcp-configuration-governance`: `authority=repo-local`; `consumer=agent,hybrid`;
  `lifecycle=authoring,validation,runtime`; `surface=mcp,schema`
- `official-surface-reuse`: `authority=official,repo-local`; `consumer=human,agent`;
  `lifecycle=authoring,validation,archive`; `surface=cli,docs`
- `openspec-validation`: `authority=repo-local`; `consumer=human,agent`; `execution=host,container`;
  `lifecycle=validation,authoring,archive,runtime`; `surface=schema,docs,cli`
- `output-governance`: `authority=repo-local`; `consumer=human,agent`;
  `lifecycle=runtime,validation`; `surface=cli,mcp,schema`
- `package-isolation`: `authority=repo-local`; `consumer=human,hybrid,agent`;
  `lifecycle=authoring,validation,implementation`; `surface=schema,docs,cli,mcp`
- `pipeline-ir`: `backend_boundary=repo-owned-ir,adapter-projection,external-runtime`;
  `lifecycle=authoring,validation,runtime,implementation`; `surface=cli,docs`
- `proof-baseline`: `authority=repo-local`; `consumer=human,agent`; `execution=container`;
  `lifecycle=validation,authoring,implementation,runtime`; `surface=cli,docs,schema,skills`
- `proof-lane-execution`: `authority=official,repo-local`; `consumer=agent,hybrid,human`;
  `execution=host,container`; `lifecycle=validation,runtime,archive`;
  `surface=cli,mcp,docs,schema,skills`
- `provider-boundaries`: `authority=repo-local`; `consumer=agent,hybrid,human`;
  `lifecycle=implementation,validation,runtime`; `surface=docs,schema,cli`
- `repo-ontology-governance`: `authority=repo-local`; `consumer=human,hybrid,agent`;
  `lifecycle=authoring,validation`; `surface=schema,docs`
- `runtime-boundary-loading`: `authority=repo-local`; `consumer=agent,hybrid`;
  `execution=host,container`; `lifecycle=runtime,validation`; `surface=schema,docs`
- `runtime-readiness`: `authority=repo-local`; `consumer=agent,hybrid,human`;
  `execution=host,container`; `lifecycle=runtime,validation`; `surface=cli,docs,schema`
- `schedule-maintenance`: `authority=repo-local`; `consumer=agent,hybrid`; `lifecycle=runtime`;
  `surface=schema,docs`
- `taxonomy-governance`: `authority=repo-local`; `consumer=human,agent`;
  `lifecycle=authoring,validation`; `surface=schema,docs`

<!-- END GENERATED: openspec-taxonomy-overview -->

---

## Navigational Concern Groups

These groups are for human navigation only. They do not create a second ownership layer.

### Governance-Oriented

- `change-lifecycle`
- `taxonomy-governance`
- `official-surface-reuse`
- `defaults-governance`
- `document-lifecycle`

### Architecture-Oriented

- `layer-direction`
- `package-isolation`
- `architecture-modeling`
- `runtime-boundary-loading`

### Agentic-Oriented

- `agent-surface-contracts`
- `control-plane-coordination`
- `provider-boundaries`
- `mcp-bridge-contracts`
- `runtime-readiness`
- `schedule-maintenance`

### Quality-Oriented

- `proof-baseline`
- `proof-lane-execution`
- `openspec-validation`
- `evidence-thresholds`

---

## Routing Algorithm

1. State the primary invariant being changed.
1. Choose the one live capability whose failure mode best matches that invariant.
1. Check the sibling `capability.toml` owner tuple and routing question if neighboring capabilities
   look similar.
1. Put the change under [`openspec/changes/`](../changes/README.md)
   (`openspec/changes/<slug>/specs/<capability>/spec.md`).
1. For active proposal capability bullets, declare dynamic facet coverage from the tracked policy:
   `facet:lifecycle`, `facet:surface`, and at least one authority coverage axis such as
   `facet:authority`, `facet:support_status`, or `facet:backend_boundary`.
1. Record any additional orthogonal dynamic context with valid `facet:<axis>=<value>` metadata in
   the proposal.
1. Do not create a new capability for facet-only variation; create one only when the owner object,
   primary invariant, or authoritative semantic layer changes.
1. Record secondary impacts in proposal, design, or tasks instead of duplicating owners.

One live requirement, one live capability owner.

---

## Dynamic Facets

Active proposal capability bullets must declare dynamic facet coverage without changing ownership:

- Syntax: `facet:<axis>=<value[,value]>`
- Required coverage: `facet:lifecycle`, `facet:surface`, and at least one authority coverage axis
  such as `facet:authority`, `facet:support_status`, or `facet:backend_boundary`
- Example: `facet:lifecycle=runtime; facet:surface=mcp; facet:authority=repo-local`
- Registry: [`.config/tooling/repo/openspec_dynamic_facets.toml`][config-openspec-dynamic-facets]

Additional facet metadata is additive only. Archived omissions remain historical diagnostics; active
proposal omissions do not satisfy repository validation.

Archived history may use the tracked history-normalization policy to translate older facet axes or
values into the current registry for evidence purposes. Active proposals must still use the current
facet registry directly.

---

## Anti-Patterns

- Reintroducing a second normative owner layer under capability specs.
- Splitting capabilities to mirror packages, teams, or temporary migration waves.
- Duplicating the same live requirement across multiple capabilities.
- Encoding `active/` or `archive/` state under [`openspec/specs/`](./).
- Treating dynamic facet metadata as ownership truth.
- Treating repo-local validators as an alternate OpenSpec dialect.

---

## Capability Spec Format

Capability specs use the official OpenSpec Requirements/Scenarios format:

```markdown
# <Capability> Specification

---

## Purpose
High-level description of the capability.

---

## Requirements

### Requirement: <Name>
The system MUST/SHALL <behavior>.

#### Scenario: <Name>
- GIVEN <precondition>
- WHEN <action>
- THEN <expected result>
```

See [`template.md`](template.md) for the full template.

---

## How Specs Evolve

Specs change through the delta spec mechanism in change folders:

1. A change at `openspec/changes/<slug>/specs/<capability>/spec.md` proposes ADDED, MODIFIED,
   REMOVED, or RENAMED requirements.
1. On archive (`openspec archive <slug>` or `/opsx:archive`), deltas merge into the main spec here.
1. Implementation status stays in the change-local `tasks.md`; specs themselves do not carry
   `active/` or `archive/` state.

Direct edits to live capability specs should be rare, but current truth still belongs in
[`openspec/specs/`](./) rather than in a parallel registry.

---

## Validation

Use official validation first:

- `openspec validate --specs`
- `openspec schema validate di-effect-spec-driven`
- `openspec templates --schema di-effect-spec-driven --json`

Repository-local checks may add policy on top of that. Live capability specs are also validated by
`check_spec_deltas` for:

- `## Purpose` section present
- `## Requirements` section present
- At least one `### Requirement:` entry
- Requirement text uses `MUST` or `SHALL`
- At least one `#### Scenario:` entry for live or delta requirements that are not removals or
  renames

Derived routing evidence is generated by `di-effect repo openspec routing-signals`, and profile
repair queues are generated by `di-effect repo openspec profile-repair plan`. These projections now
distinguish:

- direct live-history coverage,
- archived-history normalization through tracked rules,
- ambiguous or out-of-taxonomy historical entries,
- invalid archived facet metadata,
- and objective topology-health review signals.

Profile repair guidance is documented in
[`docs/guides/reference/openspec-profile-repair.md`][guide-openspec-profile-repair].

---

## Configuration

The project-level [`openspec/config.yaml`](../config.yaml) provides:

- Default schema (`di-effect-spec-driven`) for new changes affecting these specs
- Context and rules injected into AI-driven spec generation
- Per-artifact rules for the `specs` artifact type

---

## Adding a New Capability

1. Prove that no existing live capability can own the primary invariant cleanly.
1. Capture the invariant and reason in `proposal.md` under `### New Capabilities`.
1. Add the delta spec under [`openspec/changes/`](../changes/README.md)
   (`openspec/changes/<slug>/specs/<capability>/spec.md`) using [`template.md`](template.md).
1. Add `design.md` to the change when the new capability needs boundary, migration, or rollout
   rationale.
1. Add the capability profile under [`openspec/specs/`](./)
   (`openspec/specs/<capability>/capability.toml`) when the new capability is materialized, and
   update [`openspec/specs/families.toml`](families.toml) only if a new family is introduced.
1. Archive the change to materialize the live spec under [`openspec/specs/`](./)
   (`openspec/specs/<capability>/spec.md`).

[config-openspec-dynamic-facets]: ../../.config/tooling/repo/openspec_dynamic_facets.toml
[guide-openspec-profile-repair]: ../../docs/guides/reference/openspec-profile-repair.md
