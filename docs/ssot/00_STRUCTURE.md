# SSOT Documentation Structure

- **Status**: Active
- **Last Updated**: 2026-02-20
- **Reference map**: [guides/data-platform/00_INTRO/02_OVERVIEW.md](guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

Complete file tree and structure of SSOT design documentation.

______________________________________________________________________

## Directory Tree

```
docs/ssot/
├── README.md           # Quick navigation hub
├── 00_STRUCTURE.md     # This file (detailed structure)
├── 00_HOW_TO_READ.md   # Reading strategies and paths
├── REGISTRY.md         # Document registry (canonical index)
├── NOTICE.md           # SSOT context and validation tools
├── index.rst           # Sphinx index
├── core/               # Core design (18 docs)
├── adr/                # Architecture Decision Records (36 docs)
├── guides/             # Developer guides (74 docs)
└── planning/           # Roadmap and execution (4 docs)
```

______________________________________________________________________

## Core Design (18 docs)

- **00/** Onboarding (3): STATUS, QUICK_START, EXAMPLES_FAQ
- **01/** Architecture (2): LAYERS_DSL, CONCURRENCY_GRAPH
- **02/** Types (2): CORE_TYPES_SPEC, ADVANCED_TYPES
- **03/** Implementation (5): CORE, DI_SYSTEM, UTILITIES_TOOLING, HOOKS_MIDDLEWARE, TESTING_STRATEGY
- **04/** Advanced (2): COMPILATION_CACHE, LIFECYCLE_DIAGNOSTICS
- **05/** Guide (1): IMPLEMENTATION_GUIDE (comprehensive, 1875 lines)
- **06/** Policy (3): OPTIMIZATION_STRATEGY, POLICY_ENGINE, EXECUTION_SEMANTICS

______________________________________________________________________

## ADRs (36 docs)

### Foundation (001-010)

- ADR-001: Immutability
- ADR-002: Five-Layer Architecture
- ADR-005: Scope System
- ADR-013: Compilation & Caching

### Extensions (021-030)

- ADR-023: Result Monads
- ADR-029: MapBackend

### Latest (031-036)

- ADR-031: Field Capability
- ADR-034: Pipeline Orchestration
- ADR-036: Resource Limits

______________________________________________________________________

## Guides (74 docs)

- **reference/** (10): Quick ref, cheatsheet, glossary, runbooks
- **design/** (2): Style guide, organization
- **usage/** (3): Code examples, migration, enterprise
- **fp/** (1): Monad decision
- **perf/** (6): Benchmarks, tuning, monitoring
- **data-platform/** (50+): DSL, adapters, connectors, PIT/CDC, operations

______________________________________________________________________

## Statistics

- **Total**: 144 markdown files
- **Largest**: Implementation Guide (1875 lines), Code Examples (1790 lines)
- **README indexes**: 12 navigation files
- **Cross-references**: 25+ links to Research docs
