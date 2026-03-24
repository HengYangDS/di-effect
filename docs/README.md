# DI+Effect Documentation

This is the documentation hub for the di-effect repository. It maps the SSOT design system and the
research archive, and provides role-based entry points.

- **Last Updated**: 2026-03-23
- **Reference map**: This document

---

## Start Here

| Role                | Start Here                                                       | Time   | Next Steps                                                                                                                |
| ------------------- | ---------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------- |
| New Developer       | [Getting Started](onboarding/getting-started.md)                            | 15 min | [Quick Start Guide](architecture/framework-overview.md) -> [Runbook Registry](guides/reference/runbook-registry.md)   |
| Technical Architect | [Core Design](architecture/README.md)                               | 20 min | [Layers and DSL](architecture/architecture-layers.md) -> [ADR Index](adr/adr-index.md)                                     |
| Product Manager     | [Project Status](architecture/framework-overview.md)                      | 15 min | [Ecosystem Plan](planning/ecosystem/eco-001-ecosystem-plan.md) -> [Data Platform](guides/data-platform/README.md)           |
| SRE / DevOps        | [Runbook Registry](guides/reference/runbook-registry.md) | 10 min | [Operations Guide](guides/data-platform/operations.md) -> [Performance Tuning](guides/perf/README.md) |
| Release Manager     | [Release Hub](operations/release/README.md)                                 | 10 min | [CHANGELOG](operations/release/changelog.md) -> [Release Guide](operations/release/gitlab-release-guide.md)                                     |
| Researcher          | [Research Index](research/README.md)                             | 5 min  | [DolphinDB Evaluation](research/vendors/dolphindb/README.md) -> [Governance](research/platform/governance/README.md)      |

---

## Documentation Types

### SSOT (Single Source of Truth)

Purpose: formal, binding, versioned design decisions and specifications.

- Location: [`architecture/`, `guides/`, `adr/`, `dec/`, `planning/`](architecture/README.md)
- Authors: Architecture Committee
- Status: Draft / Accepted / Superseded
- Usage: foundation for code implementation and architecture review
- Entry points:
  - [Core Design](architecture/README.md) - runtime architecture
  - [ADRs](adr/adr-index.md) - architecture decision records
  - [Guides](guides/README.md) - developer guides
  - [Planning](planning/README.md) - roadmap and execution

### Research

Purpose: exploratory, evaluative, and evolving research notes.

- Location: [`research/`](research/README.md)
- Authors: individual contributors and teams
- Status: Active / Archived
- Usage: technology research, POC evaluation, vendor analysis
- Entry points:
  - [DolphinDB Evaluation](research/vendors/dolphindb/README.md)
  - [Platform Governance](research/platform/governance/README.md)

### Promotion Path

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Research["Research"] --> POC["POC validation"] --> Evidence["Evidence pack"] --> SSOT["SSOT proposal"] --> ADR["ADR (binding)"]
  ADR -->|"Feedback loop"| Research
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Research,POC,Evidence,SSOT,ADR step
```

---

## Documentation Map

### Core Documentation (Normative)

| Section          | Purpose                             | Entry Point                                                    |
| ---------------- | ----------------------------------- | -------------------------------------------------------------- |
| Core Design      | Architecture, types, implementation | [core/README.md](architecture/README.md)                          |
| ADRs             | Architecture decisions              | [adr-index.md](adr/adr-index.md)                          |
| Reference Guides | Cheatsheets, glossary, runbooks     | [reference/README.md](guides/reference/README.md)         |
| Usage Guides     | Code examples, migration            | [usage/README.md](guides/usage/README.md)                 |
| Data Platform    | Data engineering patterns           | [data-platform/README.md](guides/data-platform/README.md) |
| Performance      | Benchmarks, tuning, monitoring      | [perf/README.md](guides/perf/README.md)                   |
| Design           | Style guides, organization          | [design/README.md](guides/design/README.md)               |

### Research Documentation (Exploratory)

| Section    | Purpose                             | Entry Point                                                    |
| ---------- | ----------------------------------- | -------------------------------------------------------------- |
| DolphinDB  | Vendor evaluation (15 categories)   | [dolphindb/README.md](research/vendors/dolphindb/README.md)    |
| Governance | Platform governance (14 categories) | [governance/README.md](research/platform/governance/README.md) |

---

## Navigation by Scenario

### Add a New Feature

1. Review related ADRs: [ADR Index](adr/adr-index.md)
1. Check core types: [Core Types Spec](architecture/type-system.md)
1. Follow implementation guide: [Implementation Guide](architecture/implementation-roadmap.md)
1. Write tests: [Testing Strategy](guides/reference/testing-strategy.md)

### Debug Performance Issues

1. Check resource limits: [Resource Limits Tuning](guides/perf/resource-limits-tuning.md)
1. Use diagnostics: [Lifecycle Diagnostics](architecture/lifecycle-and-diagnostics.md)
1. Troubleshoot: [Troubleshooting Guide](guides/perf/troubleshooting.md)

### Write a New ADR

1. Use template: [ADR Template](adr/templates/adr-template.md)
1. Check dependencies: [ADR Dependency Map](adr/adr-dependency-map.md)
1. Follow style guide: [Design Style Guide](guides/design/design-style-guide.md)
1. Register document: [REGISTRY.md](operations/registry-guide.md)

### Evaluate a New Technology

1. Create research doc in [research/](research/README.md)
1. Follow the existing research structure
1. Prepare evidence pack: [POC Planning](research/vendors/dolphindb/README.md)
1. Promote to SSOT using the governance workflow

### Set Up Development Environment

1. One-page onboarding: [onboarding/getting-started.md](onboarding/getting-started.md)
1. Repo layout: [Repo Layout](guides/reference/repo-layout.md)
1. Run checks: [Runbook Registry](guides/reference/runbook-registry.md)
1. IDE setup: [IDE Tooling](guides/reference/ide-tooling.md)

---

## Building Documentation

### Sphinx Site

Build the full documentation site (HTML):

```bash
# Install documentation dependencies
python -m pip install -e "packages/di-effect-core[docs]"

# Build docs (RUN-16)
python -m scripts.run.run_docs
```

Output: `var/artifacts/docs/html/`

Entry points:

- Main index: `docs/index.rst`
- API reference: `docs/api/index.rst`
- Portal guide: `docs/portal/README.md`
- SSOT index: `docs/index.rst`

### Documentation Checks

Run SSOT validation gates (see [NOTICE.md](operations/notice.md)):

```bash
# Full policy gate (RUN-01)
python -m scripts.run.run_policy

# Doc-specific checks
# SSOT-01: doc anchors
# SSOT-02: doc naming
# SSOT-03: doc registry
# ... see operations/notice.md for full list
```

---

## Key References

- CI contract: [operations/ci-contract.md](operations/ci-contract.md)
- CI execution checklist: [operations/ci-checklist.md](operations/ci-checklist.md)
- Document Registry: [REGISTRY.md](operations/registry-guide.md)
- SSOT Notice: [NOTICE.md](operations/notice.md)
- Runbook Registry: [Runbook Registry](guides/reference/runbook-registry.md)
- Release Hub: [operations/release/README.md](operations/release/README.md)

---

## Documentation Statistics

Counts and size metrics are generated from the registry and metrics artifacts. Use these sources to
avoid manual drift:

- SSOT registry: [operations/registry-guide.md](operations/registry-guide.md)
- Size and link metrics: `var/artifacts/docs/metrics.json`

---

## Contributing

Documentation guidelines:

- SSOT: follow [Design Style Guide](guides/design/design-style-guide.md)
- Research: see existing [research documents](research/README.md) for structure reference
- ADRs: use [ADR Template](adr/templates/adr-template.md)
- All docs: register in [REGISTRY.md](operations/registry-guide.md)

Contribution workflow:

1. Check existing docs in [REGISTRY](operations/registry-guide.md)
1. Create or update documentation
1. Run validation: `python -m scripts.run.run_policy`
1. Register new docs in [REGISTRY.md](operations/registry-guide.md)
1. Update relevant indexes

See main [onboarding/contributing.md](onboarding/contributing.md) for full guidelines.

---

## External Resources

- Repository: [GitHub/GitLab URL]
- Issue tracker: [Issues URL]
- Discussion: [Link to discussion forum/slack]
