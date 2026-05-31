---
Status: stable
Date: 2026-05-14
---

# di-effect Documentation Portal

- **Last Updated**: 2026-05-14
- **Status**: Active

> **Start here.** This page is the single entry point for all project documentation, spanning every
> zone in the repository, not just the docs tree.

---

## By Role

| I am a …                    | Start with                                                                                                                                           |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **New user / integrator**   | [Getting Started](../onboarding/getting-started.md) · [Contributing](../../CONTRIBUTING.md)                                                          |
| **Developer / contributor** | [Architecture](../architecture/README.md) · [Repo Layout](../guides/reference/repo-layout.md)                                                        |
| **Operator / CI admin**     | [CI Contract](../operations/ci-contract.md) · [CI Checklist](../operations/ci-checklist.md)                                                          |
| **AI Agent**                | [Agent Guide](../../rules/agents/agents.md) · [Coordination](../../rules/agents/protocol/coordination.md) · [Manifest](../_meta/agent_manifest.json) |
| **Researcher**              | [Research Index](../studies/README.md)                                                                                                               |
| **Spec Author**             | [Spec Workflow](../guides/reference/spec-workflow.md) · [OpenSpec Specs](../../openspec/specs/README.md)                                             |

---

## By Zone (Catalog-Driven)

The repository organises documents into **zones** — each zone is a top-level governance boundary
with its own contracts, ownership, and quality gates.

### Core Documentation (docs)

| Sub-zone                  | Entry point                                                 | Description                                                  |
| ------------------------- | ----------------------------------------------------------- | ------------------------------------------------------------ |
| **Architecture** (7 docs) | [Framework Overview](../architecture/framework-overview.md) | Derived package architecture, layers, type system, lifecycle |
| **Guides** (70 docs)      | [Guides Index](../guides/README.md)                         | Data-platform, reference, usage guides                       |
| **ADR**                   | [ADR Index](../adr/adr-index.md)                            | Architecture Decision Records                                |
| **DEC**                   | [DEC Index](../dec/dec-index.md)                            | Tooling and process decisions                                |
| **Operations** (32 docs)  | [CI Contract](../operations/ci-contract.md)                 | CI, deployment, blueprint, agentic workspace                 |
| **Planning** (54 docs)    | [Planning Index](../planning/README.md)                     | Cutover, ecosystem, IR plans                                 |
| **Research** (257 docs)   | [Research Index](../studies/README.md)                      | Platform studies, vendor evaluations                         |
| **Onboarding** (6 docs)   | [Getting Started](../onboarding/getting-started.md)         | New-user paths and contribution guides                       |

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

See [`openspec/`](../../openspec/).

| Entry point                                           | Description                                                       |
| ----------------------------------------------------- | ----------------------------------------------------------------- |
| [Spec Workflow](../guides/reference/spec-workflow.md) | How to author and review specs                                    |
| [OpenSpec Specs](../../openspec/specs/README.md)      | Live capability families and capability-local current-truth specs |
| [Active Changes](../../openspec/changes/README.md)    | In-flight change proposals                                        |

### Packages (packages)

Each package ships its own README. See:

- [di-effect-tooling](../../packages/di-effect-tooling/README.md) — DocOS tooling, catalog, manifest
  generators
- Individual package READMEs live under [`packages/`](../../packages/) as `<name>/README.md`; use
  [Ecosystem Plan](../planning/archive/eco-001-ecosystem-plan.md) for the package map.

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

| Collection                | Entry point                                                    | Scope                                                                    |
| ------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------------ |
| **Getting Started**       | [Onboarding](../onboarding/getting-started.md)                 | New-user path across onboarding + architecture                           |
| **Architecture**          | [Framework Overview](../architecture/framework-overview.md)    | Derived architecture reading surfaces                                    |
| **Operations**            | [CI Contract](../operations/ci-contract.md)                    | CI, deployment, agentic workspace                                        |
| **Decisions**             | [ADR Index](../adr/README.md)                                  | ADRs + DECs                                                              |
| **Agent Operating Model** | [Agent Guide](../../rules/agents/agents.md)                    | Agent protocols across the rules and guides surfaces                     |
| **OpenSpec**              | [Spec Workflow](../guides/reference/spec-workflow.md)          | Spec workflow + capability-local specs in [`openspec/`](../../openspec/) |
| **Documentation System**  | [DocOS Design](../operations/blueprint/bp-003-docos-design.md) | DocOS operating model + adoption                                         |
| **Governance**            | [Rules Index](../../rules/README.md)                           | Cross-zone rules, guidelines, policies                                   |
| **Research**              | [Research Index](../studies/README.md)                         | Vendor + platform research                                               |

---

## Control Plane

The DocOS control plane maintains machine-readable metadata for all documents:

| Artifact           | Path                                                             | Purpose                                                     |
| ------------------ | ---------------------------------------------------------------- | ----------------------------------------------------------- |
| **Registry**       | [`docs/_meta/registry.toml`](../_meta/registry.toml)             | Canonical list of all managed documents                     |
| **Catalog**        | [`docs/_meta/catalog.json`](../_meta/catalog.json)               | Generated: entry count, zone distribution, existence checks |
| **Agent Manifest** | [`docs/_meta/agent_manifest.json`](../_meta/agent_manifest.json) | Stable paths + machine docs for agent consumption           |
| **Contracts**      | [`docs/_meta/contracts.toml`](../_meta/contracts.toml)           | Quality contracts per zone                                  |
| **Taxonomy**       | [`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml)             | Document classification vocabulary                          |
| **Stable Paths**   | [`docs/_meta/stable_paths.toml`](../_meta/stable_paths.toml)     | Frozen entry points that must not move                      |
| **Ownership**      | [`docs/_meta/ownership.toml`](../_meta/ownership.toml)           | Zone / collection / path-level ownership                    |
| **Collections**    | [`docs/_meta/collections.toml`](../_meta/collections.toml)       | Cross-zone topic groupings                                  |
| **Redirects**      | [`docs/_meta/redirects.toml`](../_meta/redirects.toml)           | Path redirect map for moved documents                       |

---

## Build & Search

- **Build**: `di-effect docs build --builder html`
- **Quality check**: `di-effect docs release rollout --mode check --from batch-04 --to batch-04`
- **Generate artifacts**: `di-effect docs artifacts control`
- **Search**: Built-in Sphinx search index
