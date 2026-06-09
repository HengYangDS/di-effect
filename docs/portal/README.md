---
Status: stable
Date: 2026-06-09
---

# di-effect Documentation Portal

- **Last Updated**: 2026-06-09
- **Status**: Active

> **Start here when the owner is unclear.** This page is a reader-task view across repository
> knowledge surfaces, not a new authority layer.

Portal pages are navigation views, not authority. Current truth remains in the subject authority
chain: Tao, OpenSpec specs, ADR / DEC, owned guides or operations, proof, and Chronicle evidence.

---

## Progressive Disclosure

Use the portal as a narrowing tool, not as a replacement for owner documents.

| Step | Start with                              | Stop expanding when                                      |
| ---- | --------------------------------------- | -------------------------------------------------------- |
| 1    | role or task row                        | the immediate owner surface is known                     |
| 2    | authority ladder                        | conflict resolution identifies the winning owner         |
| 3    | zone or collection map                  | related surfaces are needed for implementation or review |
| 4    | generated catalog, planning, or studies | the question is about coverage, history, or evidence     |

If the answer still requires combining unrelated rows, the underlying owner relation is probably
missing or stale.

---

## By Role

| I am a …                    | Start with                                                                                                                                           |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **New user / integrator**   | [Getting Started](../guides/onboarding/getting-started.md) · [Contributing](../../CONTRIBUTING.md)                                                   |
| **Developer / contributor** | [Architecture](../architecture/README.md) · [Repo Layout](../guides/reference/repo-layout.md)                                                        |
| **Operator / CI admin**     | [CI Contract](../operations/ci-contract.md) · [CI Checklist](../operations/ci-checklist.md)                                                          |
| **AI Agent**                | [Agent Guide](../../rules/agents/agents.md) · [Coordination](../../rules/agents/protocol/coordination.md) · [Manifest](../_meta/agent_manifest.json) |
| **Researcher**              | [Research Index](../studies/README.md)                                                                                                               |
| **Spec Author**             | [Spec Workflow](../guides/reference/spec-workflow.md) · [OpenSpec Specs](../../openspec/specs/README.md)                                             |
| **Docs maintainer**         | [Documentation Operating Model](../guides/reference/documentation-operating-model.md) · [Registry Guide](../operations/registry-guide.md)            |

---

## By Need

| I need to …                         | Start with                                                                                                                                                                                                                 |
| ----------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| reconstruct repository intent       | [Docs Index](../README.md) · [Tao Source Text](../../system/tao.md)                                                                                                                                                        |
| change behavior or acceptance truth | [Spec Workflow](../guides/reference/spec-workflow.md) · [OpenSpec Changes](../../openspec/changes/README.md)                                                                                                               |
| resolve an architecture decision    | [ADR Index](../decisions/adr/adr-index.md) · [DEC Index](../decisions/dec/dec-index.md)                                                                                                                                    |
| operate or recover the system       | [Runbook Registry](../guides/reference/runbook-registry.md) · [Cross-Dialog Continuity](../operations/continuity/cross-dialog-continuity-protocol.md)                                                                      |
| audit history or evidence           | [Planning Index](../planning/README.md) · [Research Index](../studies/README.md)                                                                                                                                           |
| understand the documentation system | [Documentation Operating Model](../guides/reference/documentation-operating-model.md) · [Documentation Adoption](../guides/reference/documentation-system-adoption.md) · [Registry Guide](../operations/registry-guide.md) |

---

## Authority Ladder

Use this ladder when a portal route shows more than one plausible document.

| Step             | Read first                                                           | Expand only when                                                    |
| ---------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Source judgment  | [Tao Source Text](../../system/tao.md)                               | the question is about whether a mechanism should exist              |
| Change authority | [OpenSpec Specs](../../openspec/specs/README.md), ADR, DEC           | behavior, architecture, or process authority is unclear             |
| Use authority    | owning guide, operation, runbook, package README, or skill interface | the question is about executing an accepted method                  |
| Evidence         | studies, planning archives, closeout notes, generated reports        | the question is why a decision happened or whether a claim is fresh |
| Derived view     | this portal, collections, generated catalog, agent manifest          | the question is where to start or how to browse                     |

Derived views should move the reader to an owner surface quickly. If a view contains facts that can
drift from an owner, the view is wrong, not the owner.

---

## By Zone (Catalog-Driven)

The repository organises documents into **zones** — each zone is a top-level governance boundary
with its own contracts, ownership, and quality gates.

### Core Documentation (docs)

| Sub-zone         | Entry point                                                 | Description                                                     |
| ---------------- | ----------------------------------------------------------- | --------------------------------------------------------------- |
| **Architecture** | [Framework Overview](../architecture/framework-overview.md) | Derived architecture explanations and implementation references |
| **Guides**       | [Guides Index](../guides/README.md)                         | Task-oriented usage, reference, and operating guidance          |
| **ADR**          | [ADR Index](../decisions/adr/adr-index.md)                  | Architecture decision authority                                 |
| **DEC**          | [DEC Index](../decisions/dec/dec-index.md)                  | Tooling and process decision authority                          |
| **Operations**   | [CI Contract](../operations/ci-contract.md)                 | Run, recover, audit, and blueprint surfaces                     |
| **Planning**     | [Planning Index](../planning/README.md)                     | Historical planning evidence and transition routing             |
| **Research**     | [Research Index](../studies/README.md)                      | Exploratory studies and candidate knowledge                     |
| **Onboarding**   | [Getting Started](../guides/onboarding/getting-started.md)  | Cold-start paths and contribution guides                        |
| **Generated**    | [All Docs](../_generated/all_docs.rst)                      | Derived catalogs, inventories, coverage views, and summaries    |
| **API**          | [API Reference](../api/index.rst)                           | Sphinx public API reference over package docstrings             |

### Repository Boundaries

Zones are storage and governance boundaries. They are not authority levels by themselves.

| Zone           | Root path                           | Description                                                      |
| -------------- | ----------------------------------- | ---------------------------------------------------------------- |
| **Docs**       | [`docs/`](..)                       | Human-facing documentation, decisions, operations, portal views  |
| **Research**   | [`docs/studies/`](../studies)       | Exploratory investigation before promotion into authority        |
| **Planning**   | [`docs/planning/`](../planning)     | Historical planning evidence and transition routing              |
| **Operations** | [`docs/operations/`](../operations) | Runbooks, CI contracts, recovery, closeout, blueprints, registry |
| **Rules**      | [`rules/`](../../rules)             | Agent protocols, development guidelines, lint policies           |
| **Skills**     | [`skills/`](../../skills)           | Reusable agent skill definitions and machine interfaces          |
| **OpenSpec**   | [`openspec/`](../../openspec)       | Capability specifications and change proposals                   |
| **Packages**   | [`packages/`](../../packages)       | Package README surfaces and API docs                             |
| **Examples**   | [`examples/`](../../examples)       | Runnable examples and sample configurations                      |
| **Config**     | [`.config/`](../../.config)         | Tooling configuration, CI templates, policy TOML files           |

```text
Tao + Rules -> OpenSpec / ADR / DEC -> Guides / Operations
       |                 |                       |
       |                 +--------> Packages <--- Examples
       |
       +--------> Skills / Agent Surfaces

Planning and Studies remain evidence or exploration until promoted into the owner chain.
```

### Zone Authority Ladder

The physical zone answers where a document lives. The authority ladder answers whether it can guide
current action.

| If the document is in …                                                                            | Treat it as …                           | Promote or repair by …                                                                                          |
| -------------------------------------------------------------------------------------------------- | --------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `openspec/`                                                                                        | change/spec authority or transition     | archiving complete changes and updating live capability specs                                                   |
| [docs/decisions/adr](../decisions/adr/README.md), [docs/decisions/dec](../decisions/dec/README.md) | durable decision authority              | superseding with an accepted ADR/DEC, not copying decision text into guides                                     |
| [docs/guides](../guides/README.md)                                                                 | use and method authority                | linking to specs/decisions for why, and to operations for run proof                                             |
| [docs/operations](../operations/registry-guide.md)                                                 | run, recovery, registry, and blueprint  | separating current runbooks from blueprint or closeout evidence                                                 |
| [docs/studies](../studies/README.md)                                                               | candidate evidence                      | promoting findings into OpenSpec, ADR/DEC, guide, operation, or archive                                         |
| [docs/planning](../planning/README.md)                                                             | historical planning evidence and routes | moving current execution authority to the owning domain                                                         |
| [docs/\_generated](../_generated/all_docs.rst)                                                     | generated derived views                 | regenerating from source-owned metadata rather than editing by hand                                             |
| [docs/api](../api/index.rst)                                                                       | authored API reference view             | updating package docstrings, package docs, OpenSpec, or decisions when the reference conflicts with owner truth |

### Governance & Rules (rules)

| Entry point                                    | Description                                             |
| ---------------------------------------------- | ------------------------------------------------------- |
| [Rules Index](../../rules/README.md)           | Top-level governance: contribution boundaries, policies |
| [Guidelines](../../rules/guidelines.md)        | Development guidelines (progressive index)              |
| [Agent Protocol](../../rules/agents/agents.md) | Agent execution protocol, coordination, autonomy        |

### Skills (skills)

| Entry point                                                                                          | Description                                                                                                |
| ---------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| [Skills Index](../../skills/README.md)                                                               | Skill definitions for the agentic team model                                                               |
| [Skill Interface Example](../../skills/di-effect-knowledge-surface-governance/agents/interface.yaml) | Representative machine-consumable skill spec; the full family lives under `skills/*/agents/interface.yaml` |

### Specifications (openspec/)

See [`openspec/`](../../openspec).

| Entry point                                           | Description                                                       |
| ----------------------------------------------------- | ----------------------------------------------------------------- |
| [Spec Workflow](../guides/reference/spec-workflow.md) | How to author and review specs                                    |
| [OpenSpec Specs](../../openspec/specs/README.md)      | Live capability families and capability-local current-truth specs |
| [Active Changes](../../openspec/changes/README.md)    | In-flight change proposals                                        |

### Packages (packages)

Each package ships its own README. See:

- [di-effect-tooling](../../packages/di-effect-tooling/README.md) — DocOS tooling, catalog, manifest
  generators
- Individual package READMEs live under [`packages/`](../../packages) as `<name>/README.md`; use
  [Packages](../../packages/README.md) for placement and adjacency rules.

### Configuration (.config)

Machine-readable policies and tool configurations:

- [Tooling Config Index](../../.config/tooling/README.md)
- Lint policies: [`.config/lint/README.md`](../../.config/lint/README.md)
- CI config: [`.config/ci/README.md`](../../.config/ci/README.md)
- MCP assembly: [`tools/mcp/README.md`](../../tools/mcp/README.md) +
  [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml)

---

## By Collection (Cross-Zone)

Collections group related documents that span multiple zones around a topic or audience.

| Collection                | Entry point                                                                           | Scope                                                                   |
| ------------------------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| **Getting Started**       | [Onboarding](../guides/onboarding/getting-started.md)                                 | New-user path across onboarding + architecture                          |
| **Architecture**          | [Framework Overview](../architecture/framework-overview.md)                           | Derived architecture reading surfaces                                   |
| **Operations**            | [CI Contract](../operations/ci-contract.md)                                           | CI, deployment, continuity, closeout, agentic workspace                 |
| **Decisions**             | [ADR Index](../decisions/adr/README.md)                                               | ADRs + DECs                                                             |
| **Agent Operating Model** | [Agent Guide](../../rules/agents/agents.md)                                           | Agent protocols across the rules and guides surfaces                    |
| **OpenSpec**              | [Spec Workflow](../guides/reference/spec-workflow.md)                                 | Spec workflow + capability-local specs in [`openspec/`](../../openspec) |
| **Documentation System**  | [Documentation Operating Model](../guides/reference/documentation-operating-model.md) | DocOS operating model, adoption, registry, and audit evidence           |
| **Governance**            | [Rules Index](../../rules/README.md)                                                  | Cross-zone rules, guidelines, policies                                  |
| **Research**              | [Research Index](../studies/README.md)                                                | Vendor + platform research                                              |

---

## Control Plane

The DocOS control plane keeps authority and projections separate: control metadata is the reviewable
source of truth, while generated projections are refreshed from that source and the tracked document
corpus.

| Artifact                      | Class                | Authority        | Path                                                                                                                     | Purpose                                       |
| ----------------------------- | -------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------- |
| **Directive Payload**         | Control metadata     | Source of truth  | [`docs/_meta/agent_directives/command_plane_convergence.json`](../_meta/agent_directives/command_plane_convergence.json) | Active command-plane directive                |
| **Agent Harness Surface Map** | Control metadata     | Source of truth  | [`docs/_meta/agent_harness_surface_map.json`](../_meta/agent_harness_surface_map.json)                                   | Agent harness surface coverage                |
| **Collections**               | Control metadata     | Source of truth  | [`docs/_meta/collections.toml`](../_meta/collections.toml)                                                               | Cross-zone topic groupings                    |
| **Contracts**                 | Control metadata     | Source of truth  | [`docs/_meta/contracts.toml`](../_meta/contracts.toml)                                                                   | Quality contracts per zone                    |
| **Decision Families**         | Control metadata     | Source of truth  | [`docs/_meta/decision_families.toml`](../_meta/decision_families.toml)                                                   | ADR/DEC family registry                       |
| **Ownership**                 | Control metadata     | Source of truth  | [`docs/_meta/ownership.toml`](../_meta/ownership.toml)                                                                   | Zone, collection, and path ownership          |
| **Redirects**                 | Control metadata     | Source of truth  | [`docs/_meta/redirects.toml`](../_meta/redirects.toml)                                                                   | Redirect map for moved documents              |
| **Registry**                  | Control metadata     | Source of truth  | [`docs/_meta/registry.toml`](../_meta/registry.toml)                                                                     | Canonical list of managed documents           |
| **Stable Paths**              | Control metadata     | Source of truth  | [`docs/_meta/stable_paths.toml`](../_meta/stable_paths.toml)                                                             | Frozen entry points                           |
| **Taxonomy**                  | Control metadata     | Source of truth  | [`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml)                                                                     | Subject, role, state, and relation vocabulary |
| **Agent Manifest**            | Generated projection | Derived artifact | [`docs/_meta/agent_manifest.json`](../_meta/agent_manifest.json)                                                         | Stable paths and machine docs for agents      |
| **Catalog**                   | Generated projection | Derived artifact | [`docs/_meta/catalog.json`](../_meta/catalog.json)                                                                       | Entry counts, zones, and existence checks     |
| **Decision Record Manifest**  | Generated projection | Derived artifact | [`docs/_meta/decision_record_manifest.json`](../_meta/decision_record_manifest.json)                                     | Decision record projection                    |
| **Fact Ledger**               | Generated projection | Derived artifact | [`docs/_meta/fact_ledger.json`](../_meta/fact_ledger.json)                                                               | Document facts and relation edges             |
| **Health Report**             | Generated projection | Derived artifact | [`docs/_meta/health-report.md`](../_meta/health-report.md)                                                               | Control-plane health summary                  |

---

## Build & Search

- **Build**: `di-effect docs build`
- **Quality check**: `di-effect docs check fast`
- **Generate artifacts**: `di-effect docs artifacts control`
- **Search**: Built-in Sphinx search index
