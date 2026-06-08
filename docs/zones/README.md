---
Status: stable
Date: 2026-04-14
---

# Documentation Zones

- **Status**: Active
- **Last Updated**: 2026-06-08

This page is a derived zone map. It helps readers choose a storage and governance boundary after
they know the role or task. Current truth remains in the owner documents linked from each zone.

---

## Zone Map

| Zone           | Root Path                            | Description                                                      |
| -------------- | ------------------------------------ | ---------------------------------------------------------------- |
| **Docs**       | [`docs/`](../)                       | Human-facing documentation, decisions, operations, portal views  |
| **Research**   | [`docs/studies/`](../studies/)       | Exploratory investigation before promotion into authority        |
| **Planning**   | [`docs/planning/`](../planning/)     | Historical planning evidence and transition routing              |
| **Operations** | [`docs/operations/`](../operations/) | Runbooks, CI contracts, recovery, closeout, blueprints, registry |
| **Rules**      | [`rules/`](../../rules/)             | Agent protocols, development guidelines, lint policies           |
| **Skills**     | [`skills/`](../../skills/)           | Reusable agent skill definitions and machine interfaces          |
| **OpenSpec**   | [`openspec/`](../../openspec/)       | Capability specifications and change proposals                   |
| **Packages**   | [`packages/`](../../packages/)       | Package README surfaces and API docs                             |
| **Examples**   | [`examples/`](../../examples/)       | Runnable examples and sample configurations                      |
| **Config**     | [`.config/`](../../.config/)         | Tooling configuration, CI templates, policy TOML files           |

---

## How Zones Relate

```text
Tao + Rules ──► OpenSpec / ADR / DEC ──► Guides / Operations
       │                 │                       │
       │                 └────────► Packages ◄── Examples
       │
       └────────► Skills / Agent Surfaces

Planning and Studies remain evidence or exploration until promoted into the owner chain.
```

---

## Zone Authority Ladder

Zones are storage and governance boundaries. They are not authority levels by themselves. Use this
ladder before moving or rewriting content.

| If the document is in … | Treat it as …                           | Promote or repair by …                                                      |
| ----------------------- | --------------------------------------- | --------------------------------------------------------------------------- |
| `openspec/`             | change/spec authority or transition     | archiving complete changes and updating live capability specs               |
| `docs/adr`, `docs/dec`  | durable decision authority              | superseding with an accepted ADR/DEC, not copying decision text into guides |
| `docs/guides`           | use and method authority                | linking to specs/decisions for why, and to operations for run proof         |
| `docs/operations`       | run, recovery, registry, and blueprint  | separating current runbooks from blueprint or closeout evidence             |
| `docs/studies`          | candidate evidence                      | promoting findings into OpenSpec, ADR/DEC, guide, operation, or archive     |
| `docs/planning`         | historical planning evidence and routes | moving current execution authority to the owning domain                     |
| generated surfaces      | derived views                           | regenerating from source-owned metadata rather than editing by hand         |

The physical zone should answer where a document lives. The authority ladder should answer whether
it can guide current action.

---

## Control Plane

All zones are tracked by the DocOS control plane:

- **Registry**: [`docs/_meta/registry.toml`](../_meta/registry.toml) — every document registered
  with zone, type, authority
- **Catalog**: [`docs/_meta/catalog.json`](../_meta/catalog.json) — machine-readable inventory with
  existence checks
- **Manifest**: [`docs/_meta/agent_manifest.json`](../_meta/agent_manifest.json) — stable paths and
  machine docs for agents
- **Ownership**: [`docs/_meta/ownership.toml`](../_meta/ownership.toml) — zone and collection owners
- **Collections**: [`docs/_meta/collections.toml`](../_meta/collections.toml) — cross-zone logical
  groupings

---

## Entry Points

- [Portal Overview](../portal/README.md) — role-based navigation
- [Docs Root](../README.md) — progressive reader paths and authority ladder
- [Architecture Layers](../architecture/architecture-layers.md) — system design
- [Getting Started](../onboarding/getting-started.md) — new developer onboarding
- [Planning Directory](../planning/README.md) — historical planning evidence
