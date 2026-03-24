# Documentation Zones

- **Status**: Active
- **Last Updated**: 2026-03-24

This section provides navigational landing pages for all documentation zones
managed by DocOS. Each zone represents a distinct knowledge area in the repository.

---

## Zone Map

| Zone           | Root Path          | Description                                                       |
| -------------- | ------------------ | ----------------------------------------------------------------- |
| **SSOT**       | `docs/`            | Normative design documentation — architecture, guides, ADRs, DECs |
| **Research**   | `docs/research/`   | Exploratory investigation — platform R&D, vendor evaluations      |
| **Operations** | `docs/operations/` | Deployment checklists, CI contracts, blueprints, registry         |
| **Rules**      | `rules/`           | Agent protocols, development guidelines, lint policies            |
| **Skills**     | `skills/`          | Reusable agent skill definitions and OpenAI tool manifests        |
| **OpenSpec**   | `openspec/`        | Capability specifications and change proposals                    |
| **Packages**   | `packages/`        | Python package documentation — per-package README and API docs    |
| **Examples**   | `examples/`        | Hands-on tutorials and sample configurations                      |
| **Config**     | `.config/`         | Tooling configuration, CI templates, policy TOML files            |

---

## How Zones Relate

```text
Rules (governance) ──► SSOT (policy) ──► Operations (execution)
                                    │
Skills (agent tools) ◄──────────────┤
                                    │
OpenSpec (specs) ◄──────────────────┘
                                    │
Packages (libraries) ◄─── Examples (tutorials)
```

---

## Control Plane

All zones are tracked by the DocOS control plane:

- **Registry**: `docs/_meta/registry.toml` — every document registered with zone, type, authority
- **Catalog**: `docs/_meta/catalog.json` — machine-readable inventory with existence checks
- **Manifest**: `docs/_meta/agent_manifest.json` — stable paths and machine docs for agents
- **Ownership**: `docs/_meta/ownership.toml` — zone and collection owners
- **Collections**: `docs/_meta/collections.toml` — cross-zone logical groupings

---

## Entry Points

- [Portal Overview](../portal/README.md) — role-based navigation
- [Architecture Layers](../architecture/architecture-layers.md) — system design
- [Getting Started](../onboarding/getting-started.md) — new developer onboarding
