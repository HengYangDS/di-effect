# SSOT Documentation Structure

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [guides/data-platform/00_INTRO/02_OVERVIEW.md](guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao
  -> Fa -> Shu -> Yong)

Complete file tree and structure of SSOT design documentation.

---

## Directory Tree

```text
docs/ssot/
├── README.md           # Quick navigation hub
├── 00_STRUCTURE.md     # This file (detailed structure)
├── 00_HOW_TO_READ.md   # Reading strategies and paths
├── REGISTRY.md         # Document registry (canonical index)
├── NOTICE.md           # SSOT context and validation tools
├── index.rst           # Sphinx index
├── core/               # Core design (25 docs)
├── adr/                # Architecture Decision Records (43 docs)
│   └── templates/      # ADR templates
├── guides/             # Developer guides (89 docs)
└── planning/           # Roadmap and execution (7 docs)
```

---

## Core Design (25 docs)

- **00/** Onboarding (5): STATUS, DOC_AUDIT, QUICK_START, EXAMPLES_FAQ, EXAMPLES_FAQ_APPENDIX
- **01/** Architecture (2): LAYERS_DSL, CONCURRENCY_GRAPH
- **02/** Types (2): CORE_TYPES_SPEC, ADVANCED_TYPES
- **03/** Implementation (6): CORE, DI_SYSTEM, UTILITIES, HOOKS_PLUGINS, TESTING,
  IMPLEMENTATION_APPENDIX
- **04/** Advanced (2): COMPILATION_CACHE, LIFECYCLE_DIAGNOSTICS
- **05/** Guide (5): IMPLEMENTATION_GUIDE + PHASE1..PHASE4
- **06/** Policy (2): OPTIMIZATION_STRATEGY, POLICY_ENGINE

---

## ADRs (43 docs)

See [adr/ADR_INDEX.md](adr/ADR_INDEX.md) for the canonical list and status.

---

## Guides (89 docs)

- **reference/** (15): Quick ref, cheatsheet, glossary, runbooks
- **design/** (3): Style guide, organization
- **usage/** (9): Code examples, migration, enterprise
- **fp/** (2): Functional patterns
- **perf/** (8): Benchmarks, tuning, monitoring
- **data-platform/** (51): DSL, adapters, connectors, PIT/CDC, operations

---

## Statistics

- **Total**: 172 markdown files under `docs/ssot/`
- **README indexes**: 14 navigation files
- **Metrics**: see `var/artifacts/docs/metrics.json` for size and link stats
