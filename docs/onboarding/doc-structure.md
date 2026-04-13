# SSOT Documentation Structure

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SSOT Index](../README.md)

Complete file tree and structure of SSOT design documentation. Large documents are split into
section folders that share the base name of the parent file (without `.md`). Use the parent file as
the entry point and the section index inside it for navigation.

## Directory Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
root["docs"]
readme["README.md"]
structure["structure.md"]
how_to["how-to-read.md"]
operations["operations/"]
registry_guide["registry-guide.md"]
notice["notice.md"]
index_rst["index.rst"]
core["core/"]
adr["adr/"]
adr_current["current/"]
adr_archives["archive/"]
adr_reports["reports/"]
adr_templates["templates/"]
guides["guides/"]
planning["planning/"]
root --> readme
root --> structure
root --> how_to
root --> operations
root --> index_rst
root --> core
root --> adr
root --> guides
root --> planning
operations --> registry_guide
operations --> notice
adr --> adr_current
adr --> adr_archives
adr --> adr_reports
adr --> adr_templates
```

Key entries:

- [docs/README.md](../README.md): Quick navigation hub.
- [docs/onboarding/doc-structure.md](doc-structure.md): This file (detailed structure).
- [docs/onboarding/how-to-read.md](how-to-read.md): Reading strategies and paths.
- [docs/operations/](../operations/): Operations guides and generated registry views (start with
  [notice.md](../operations/notice.md)).
- [operations/registry-guide.md](../operations/registry-guide.md): Document registry view
  (canonical generated index).
- [operations/notice.md](../operations/notice.md): SSOT context and validation tools.
- [docs/index.rst](../index.rst): Sphinx index.
- [docs/architecture/](../architecture/): Core design surfaces (see [Architecture README](../architecture/README.md) and
  the registry for the full list).
- [adr/README.md](../adr/README.md): Architecture Decision Records hub.
- [adr/adr-index.md](../adr/adr-index.md): Active ADR index and status.
- [docs/adr/archive/](../adr/archive/): Superseded ADRs.
- [docs/adr/reports/](../adr/reports/): ADR audit and supporting analysis.
- [docs/adr/templates/](../adr/templates/): ADR templates.
- [guides/README.md](../guides/README.md): Developer guides (see registry).
- [planning/README.md](../planning/README.md): Roadmap and execution.

______________________________________________________________________

## Core Design

- **00/** Onboarding: STATUS, DOC_AUDIT, QUICK_START (sections in `01_QUICK_START/`), EXAMPLES_FAQ,
  EXAMPLES_FAQ_APPENDIX (sections in 03_EXAMPLES_FAQ_APPENDIX/).
- **01/** Architecture: LAYERS_DSL (sections in 01_LAYERS_DSL/), CONCURRENCY_GRAPH.
- **02/** Types: CORE_TYPES_SPEC (sections in 01_CORE_TYPES_SPEC/), ADVANCED_TYPES.
- **03/** Implementation: CORE, DI_SYSTEM, UTILITIES, HOOKS_PLUGINS, TESTING,
  IMPLEMENTATION_APPENDIX.
- **04/** Advanced: COMPILATION_CACHE, LIFECYCLE_DIAGNOSTICS (sections in
  02_LIFECYCLE_DIAGNOSTICS/).
- **05/** Guide: IMPLEMENTATION_GUIDE + PHASE1..PHASE4 (PHASE1/PHASE4 split into section folders).
- **06/** Policy: OPTIMIZATION_STRATEGY, POLICY_ENGINE.

______________________________________________________________________

## ADRs

- **current/**: Active ADRs; primary file per ADR, with optional section folders for appendices.
- **archive/**: Superseded ADRs retained for history.
- **reports/**: Audit report and supporting analysis sections.

See [ADR Index (di-effect-core)](../adr/adr-index.md) for the canonical list and status.

______________________________________________________________________

## Guides

- [**reference/**](../guides/reference/): Quick ref, cheatsheet, glossary, runbooks (large docs split into section folders).
- [**design/**](../guides/design/): Style guide, organization (style guide split into section folder).
- [**usage/**](../guides/usage/): Code examples, migration, enterprise (migration + application patterns split into
  section folders).
- [**fp/**](../guides/fp/): Functional patterns.
- [**perf/**](../guides/perf/): Benchmarks, tuning, monitoring (metrics + troubleshooting split into section folders).
- [**data-platform/**](../guides/data-platform/): DSL, adapters, connectors, PIT/CDC, operations (large guides split into
  section folders).

______________________________________________________________________

## Statistics

- **Counts**: see [REGISTRY - Document Registry (SSOT)](../operations/registry-guide.md) for
  canonical doc counts and identifiers.
- **Metrics**: see `var/artifacts/docs/metrics.json` for size and link stats.
