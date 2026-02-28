# DI+Effect Documentation

This is the documentation hub for the di-effect repository. It maps the SSOT design system and the
research archive, and provides role-based entry points.

- **Last Updated**: 2026-02-28

---

## Start Here

| Role                | Start Here                                                       | Time   | Next Steps                                                                                                                |
| ------------------- | ---------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------- |
| New Developer       | [QUICKSTART.md](QUICKSTART.md)                                   | 15 min | [Quick Start Guide](ssot/core/00/01_QUICK_START.md) -> [Code Examples](ssot/guides/usage/01_CODE_EXAMPLES.md)             |
| Technical Architect | [ARCHITECTURE.md](ARCHITECTURE.md)                               | 20 min | [Layers and DSL](ssot/core/01/01_LAYERS_DSL.md) -> [ADR Index](ssot/adr/ADR_INDEX.md)                                     |
| Product Manager     | [Project Status](ssot/core/00/00_STATUS.md)                      | 15 min | [Ecosystem Plan](ssot/planning/00/01_ECOSYSTEM_PLAN.md) -> [Data Platform](ssot/guides/data-platform/README.md)           |
| SRE / DevOps        | [Runbook Registry](ssot/guides/reference/05_RUNBOOK_REGISTRY.md) | 10 min | [Operations Guide](ssot/guides/data-platform/07_OPERATIONS/README.md) -> [Performance Tuning](ssot/guides/perf/README.md) |
| Release Manager     | [Release Hub](release/README.md)                                 | 10 min | [CHANGELOG](release/CHANGELOG.md) -> [Release Guide](release/GITLAB_RELEASE_GUIDE.md)                                     |
| Researcher          | [Research Index](research/README.md)                             | 5 min  | [DolphinDB Evaluation](research/vendors/dolphindb/README.md) -> [Governance](research/platform/governance/README.md)      |

---

## Documentation Types

### SSOT (Single Source of Truth)

Purpose: formal, binding, versioned design decisions and specifications.

- Location: [`ssot/`](ssot/README.md)
- Authors: Architecture Committee
- Status: Draft / Accepted / Superseded
- Usage: foundation for code implementation and architecture review
- Entry points:
  - [Core Design](ssot/core/README.md) - runtime architecture
  - [ADRs](ssot/adr/ADR_INDEX.md) - architecture decision records
  - [Guides](ssot/guides/README.md) - developer guides
  - [Planning](ssot/planning/README.md) - roadmap and execution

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

```text
Research (Exploration) -> POC Validation -> Evidence Pack -> SSOT Proposal -> ADR (Binding)
         ^                                                                   |
         +--------------------- Feedback and Iteration ----------------------+
```

---

## Documentation Map

### Core Documentation (Normative)

| Section          | Files | Purpose                             | Entry Point                                                    |
| ---------------- | ----- | ----------------------------------- | -------------------------------------------------------------- |
| Core Design      | 25    | Architecture, types, implementation | [core/README.md](ssot/core/README.md)                          |
| ADRs             | 43    | Architecture decisions              | [ADR_INDEX.md](ssot/adr/ADR_INDEX.md)                          |
| Reference Guides | 15    | Cheatsheets, glossary, runbooks     | [reference/README.md](ssot/guides/reference/README.md)         |
| Usage Guides     | 9     | Code examples, migration            | [usage/README.md](ssot/guides/usage/README.md)                 |
| Data Platform    | 51    | Data engineering patterns           | [data-platform/README.md](ssot/guides/data-platform/README.md) |
| Performance      | 8     | Benchmarks, tuning, monitoring      | [perf/README.md](ssot/guides/perf/README.md)                   |
| Design           | 3     | Style guides, organization          | [design/README.md](ssot/guides/design/README.md)               |

### Research Documentation (Exploratory)

| Section    | Files | Purpose                             | Entry Point                                                    |
| ---------- | ----- | ----------------------------------- | -------------------------------------------------------------- |
| DolphinDB  | 145   | Vendor evaluation (15 categories)   | [dolphindb/README.md](research/vendors/dolphindb/README.md)    |
| Governance | 102   | Platform governance (14 categories) | [governance/README.md](research/platform/governance/README.md) |

---

## Navigation by Scenario

### Add a New Feature

1. Review related ADRs: [ADR Index](ssot/adr/ADR_INDEX.md)
2. Check core types: [Core Types Spec](ssot/core/02/01_CORE_TYPES_SPEC.md)
3. Follow implementation guide: [Implementation Guide](ssot/core/05/01_IMPLEMENTATION_GUIDE.md)
4. Write tests: [Testing Strategy](ssot/guides/reference/04_TESTING_STRATEGY.md)

### Debug Performance Issues

1. Check resource limits: [Resource Limits Tuning](ssot/guides/perf/02_RESOURCE_LIMITS_TUNING.md)
2. Use diagnostics: [Lifecycle Diagnostics](ssot/core/04/02_LIFECYCLE_DIAGNOSTICS.md)
3. Troubleshoot: [Troubleshooting Guide](ssot/guides/perf/06_TROUBLESHOOTING.md)

### Write a New ADR

1. Use template: [ADR Template](ssot/adr/templates/ADR_TEMPLATE.md)
2. Check dependencies: [ADR Dependency Map](ssot/adr/ADR_DEPENDENCY_MAP.md)
3. Follow style guide: [Design Style Guide](ssot/guides/design/01_DESIGN_STYLE_GUIDE.md)
4. Register document: [REGISTRY.md](ssot/REGISTRY.md)

### Evaluate a New Technology

1. Create research doc in [research/](research/README.md)
2. Follow the existing research structure
3. Prepare evidence pack: [POC Planning](research/vendors/dolphindb/02_poc_planning/README.md)
4. Promote to SSOT using the governance workflow

### Set Up Development Environment

1. Quick start: [QUICKSTART.md](QUICKSTART.md)
2. Repo layout: [Repo Layout](ssot/guides/reference/06_REPO_LAYOUT.md)
3. Run checks: [Runbook Registry](ssot/guides/reference/05_RUNBOOK_REGISTRY.md)
4. IDE setup: [IDE Tooling](ssot/guides/reference/10_IDE_TOOLING.md)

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
- SSOT index: `docs/ssot/index.rst`

### Documentation Checks

Run SSOT validation gates (see [NOTICE.md](ssot/NOTICE.md)):

```bash
# Full policy gate (RUN-01)
python -m scripts.run.run_policy

# Doc-specific checks
# SSOT-01: doc anchors
# SSOT-02: doc naming
# SSOT-03: doc registry
# ... see ssot/NOTICE.md for full list
```

---

## Key References

- Document Registry: [REGISTRY.md](ssot/REGISTRY.md)
- SSOT Notice: [NOTICE.md](ssot/NOTICE.md)
- Runbook Registry: [05_RUNBOOK_REGISTRY.md](ssot/guides/reference/05_RUNBOOK_REGISTRY.md)
- Release Hub: [release/README.md](release/README.md)

---

## Documentation Statistics

Counts exclude generated docs under `docs/_generated/`, `docs/_static/`, and `docs/_templates/`.

- Total documents: 439 markdown/RST files
- SSOT documents: 172 files (core, ADRs, guides, planning)
- Research documents: 249 files (DolphinDB, governance)
- README navigation files: 49 files
- Total directories: 64 directories
- Largest documents (by line count):
  - Data Platform Appendix: 1513 lines
  - Reliability Integration: 1243 lines
  - Migration Guide: 1203 lines

---

## Contributing

Documentation guidelines:

- SSOT: follow [Design Style Guide](ssot/guides/design/01_DESIGN_STYLE_GUIDE.md)
- Research: see existing [research documents](research/README.md) for structure reference
- ADRs: use [ADR Template](ssot/adr/templates/ADR_TEMPLATE.md)
- All docs: register in [REGISTRY.md](ssot/REGISTRY.md)

Contribution workflow:

1. Check existing docs in [REGISTRY](ssot/REGISTRY.md)
2. Create or update documentation
3. Run validation: `python -m scripts.run.run_policy`
4. Register new docs in [REGISTRY.md](ssot/REGISTRY.md)
5. Update relevant indexes

See main [CONTRIBUTING.md](CONTRIBUTING.md) for full guidelines.

---

## External Resources

- Repository: [GitHub/GitLab URL]
- Issue tracker: [Issues URL]
- Discussion: [Link to discussion forum/slack]
- Reference map:
  [guides/data-platform/00_INTRO/02_OVERVIEW.md](ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)
