# SSOT Documentation Structure

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [SSOT Index](README.md)

Complete file tree and structure of SSOT design documentation. Large documents are split into
section folders that share the base name of the parent file (without `.md`). Use the parent file as
the entry point and the section index inside it for navigation.

---

## Directory Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  root["docs/ssot"]
  readme["README.md"]
  structure["00_STRUCTURE.md"]
  how_to["00_HOW_TO_READ.md"]
  registry["REGISTRY.md"]
  notice["NOTICE.md"]
  index_rst["index.rst"]
  core["core/"]
  adr["adr/"]
  adr_current["current/"]
  adr_archives["archives/"]
  adr_reports["reports/"]
  adr_templates["templates/"]
  guides["guides/"]
  planning["planning/"]
  root --> readme
  root --> structure
  root --> how_to
  root --> registry
  root --> notice
  root --> index_rst
  root --> core
  root --> adr
  root --> guides
  root --> planning
  adr --> adr_current
  adr --> adr_archives
  adr --> adr_reports
  adr --> adr_templates
```

Key entries:

- README.md: Quick navigation hub.
- 00_STRUCTURE.md: This file (detailed structure).
- 00_HOW_TO_READ.md: Reading strategies and paths.
- REGISTRY.md: Document registry (canonical index).
- NOTICE.md: SSOT context and validation tools.
- index.rst: Sphinx index.
- core/: Core design (see registry for full list).
- adr/: Architecture Decision Records (hub).
- adr/current/: Active ADRs (one file per ADR).
- adr/archives/: Superseded ADRs.
- adr/reports/: ADR audit and supporting analysis.
- adr/templates/: ADR templates.
- guides/: Developer guides (see registry).
- planning/: Roadmap and execution.

---

## Core Design

- **00/** Onboarding: STATUS, DOC_AUDIT, QUICK_START (sections in `01_QUICK_START/`), EXAMPLES_FAQ,
  EXAMPLES_FAQ_APPENDIX (sections in `03_EXAMPLES_FAQ_APPENDIX/`).
- **01/** Architecture: LAYERS_DSL (sections in `01_LAYERS_DSL/`), CONCURRENCY_GRAPH.
- **02/** Types: CORE_TYPES_SPEC (sections in `01_CORE_TYPES_SPEC/`), ADVANCED_TYPES.
- **03/** Implementation: CORE, DI_SYSTEM, UTILITIES, HOOKS_PLUGINS, TESTING,
  IMPLEMENTATION_APPENDIX.
- **04/** Advanced: COMPILATION_CACHE, LIFECYCLE_DIAGNOSTICS (sections in
  `02_LIFECYCLE_DIAGNOSTICS/`).
- **05/** Guide: IMPLEMENTATION_GUIDE + PHASE1..PHASE4 (PHASE1/PHASE4 split into section folders).
- **06/** Policy: OPTIMIZATION_STRATEGY, POLICY_ENGINE.

---

## ADRs

- **current/**: Active ADRs; primary file per ADR, with optional section folders for appendices.
- **archives/**: Superseded ADRs retained for history.
- **reports/**: Audit report and supporting analysis sections.

See [ADR Index (di-effect-core)](adr/ADR_INDEX.md) for the canonical list and status.

---

## Guides

- **reference/**: Quick ref, cheatsheet, glossary, runbooks (large docs split into section folders).
- **design/**: Style guide, organization (style guide split into section folder).
- **usage/**: Code examples, migration, enterprise (migration + application patterns split into
  section folders).
- **fp/**: Functional patterns.
- **perf/**: Benchmarks, tuning, monitoring (metrics + troubleshooting split into section folders).
- **data-platform/**: DSL, adapters, connectors, PIT/CDC, operations (large guides split into
  section folders).

---

## Statistics

- **Counts**: see [REGISTRY - Document Registry (SSOT)](REGISTRY.md) for canonical doc counts and
  identifiers.
- **Metrics**: see `var/artifacts/docs/metrics.json` for size and link stats.
