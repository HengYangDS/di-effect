# di-effect Documentation Portal

> **Start here.** This page is the single entry point for all project documentation.

---

## By Role

| I am a … | Start with |
|----------|-----------|
| **New user / integrator** | [Getting Started](../onboarding/getting-started.md) · [Contributing](../onboarding/contributing.md) |
| **Developer / contributor** | [Architecture](../architecture/README.md) · [Repo Layout](../guides/reference/06_REPO_LAYOUT.md) |
| **Operator / CI admin** | [CI Contract](../operations/ci-contract.md) · [CI Checklist](../operations/ci-checklist.md) |
| **AI Agent** | [Agent Guide](../../rules/agents/AGENTS.md) · [Coordination](../../rules/agents/COORDINATION.md) |
| **Researcher** | [Research Index](../research/README.md) |

---

## By Topic

### Core Architecture
- [Framework Overview](../architecture/00_FRAMEWORK_OVERVIEW.md)
- [Architecture Layers](../architecture/01_ARCHITECTURE_LAYERS.md)
- [Type System](../architecture/02_TYPE_SYSTEM.md)
- [Implementation Reference](../architecture/03_IMPLEMENTATION_REFERENCE.md)
- [Lifecycle & Diagnostics](../architecture/04_LIFECYCLE_AND_DIAGNOSTICS.md)

### Guides
- [Data Platform](../guides/data-platform/README.md)
- [Reference](../guides/reference/README.md)
- [Usage](../guides/usage/README.md)

### Decisions
- [ADR Index](../adr/README.md)
- [DEC Index](../dec/README.md)

### Operations
- [Blueprint](../operations/blueprint/README.md)
- [Agentic Workspace](../operations/agentic-workspace.md)

### Specifications (OpenSpec)
- [Spec Workflow](../guides/reference/12_SPEC_WORKFLOW.md)
- [Domain Specs](../../openspec/specs/README.md)
- [Active Changes](../../openspec/changes/README.md)

---

## API Reference

- [API Index](../api/index.rst) — Auto-generated from package docstrings

---

## Documentation System

- [Documentation Operating Model](../guides/reference/21_DOCUMENTATION_OPERATING_MODEL.md)
- [Adoption Contract](../guides/reference/22_DOCUMENTATION_SYSTEM_ADOPTION.md)
- [Agent Operating Model](../guides/reference/23_QUANT_PRIVATE_FUND_AGENT_OPERATING_MODEL.md)

---

## Build & Search

- **Build**: `python -m sphinx docs docs/_build -b html`
- **Search**: Built-in Sphinx search index; optional Algolia DocSearch for hosted deployments
- **Versioning**: Release versions from Git tags; ReadTheDocs builds per tag
