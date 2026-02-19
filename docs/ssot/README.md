# DI+Effect Framework - Design Document Index

- **Project**: di-effect-core DI+Effect framework
- **Phase**: Design + implementation complete; release readiness in progress
- **Last Updated**: 2026-02-14
- **Status**: Active
- **Reference map**: [guides/data-platform/00_INTRO/02_OVERVIEW.md](guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Documentation Guide

### Quick Start

| Document                                               | Purpose                     | Read Time  |
| ------------------------------------------------------ | --------------------------- | ---------- |
| [guides/reference/01_QUICK_REFERENCE.md](guides/reference/01_QUICK_REFERENCE.md) | 5-minute overview           | 5 minutes  |
| [core/00/00_STATUS.md](core/00/00_STATUS.md) | Project status overview     | 15 minutes |
| [core/00/01_QUICK_START.md](core/00/01_QUICK_START.md)     | Quick start + API reference | 30 minutes |

- **Recommended path**: QUICK_REFERENCE → 00_STATUS → 01_QUICK_START → Other docs
- **Index**: [core/README.md](core/README.md) | [guides/README.md](guides/README.md)
- **Notice**: [NOTICE.md](NOTICE.md) - SSOT context and validation tools

### Autonomous Workflow

- Run RUN-53 to apply unattended maintenance and policy checks.
- Use RUN-54 to summarize and gate assumption defaults.
- Follow `guides/reference/09_AUTONOMOUS_EXECUTION.md` for the protocol.

---

## Documentation Structure

```text
docs/ssot/
├── README.md # this document
├── REGISTRY.md # document registry (SSOT)
├── NOTICE.md # SSOT notice
│
├── core/ # core design docs (18, incl. README index)
│ ├── README.md # core docs index (61 lines)
│ ├── 00/ # onboarding
│ │ ├── 00_STATUS.md # project status (462 lines)
│ │ ├── 01_QUICK_START.md # quick start (776 lines)
│ │ └── 02_EXAMPLES_FAQ.md # examples and FAQ (611 lines)
│ ├── 01/ # architecture design
│ │ ├── 01_LAYERS_DSL.md # layers and DSL (935 lines)
│ │ └── 02_CONCURRENCY_GRAPH.md # concurrency and graph algorithms (322 lines)
│ ├── 02/ # type system
│ │ ├── 01_CORE_TYPES_SPEC.md # core types (937 lines)
│ │ └── 02_ADVANCED_TYPES.md # advanced types + type system management (incl. §5.1.1) (338 lines)
│ ├── 03/ # implementation
│ │ ├── 01_CORE_TYPES_IMPLEMENTATION.md # core types implementation (587 lines)
│ │ ├── 02_DI_SYSTEM.md # DI system implementation (incl. ADR-011) (1004 lines)
│ │ ├── 03_UTILITIES.md # utilities implementation (478 lines)
│ │ ├── 04_HOOKS_PLUGINS.md # extension mechanisms (321 lines)
│ │ └── 05_TESTING.md # testing specification (700 lines)
│ ├── 04/ # advanced features
│ │ ├── 01_COMPILATION_CACHE.md # compilation cache (438 lines)
│ │ └── 02_LIFECYCLE_DIAGNOSTICS.md # lifecycle diagnostics (751 lines)
│ ├── 05/ # implementation guide
│ │ └── 01_IMPLEMENTATION_GUIDE.md # implementation guide + type system (incl. Appendix B) (1825 lines)
│ └── 06/ # optimization and policy
│   ├── 01_OPTIMIZATION_STRATEGY.md # optimization strategy (143 lines)
│   └── 02_POLICY_ENGINE.md # policy engine (105 lines)
│
├── adr/ # architecture decision records (40 docs)
│ ├── README.md # ADR index and reading guide
│ ├── ADR_TEMPLATE.md # ADR template
│ ├── ADR_INDEX.md # ADR reading order SSOT
│ ├── ADR_DEPENDENCY_MAP.md # ADR dependency map
│ ├── ADR_AUDIT_REPORT.md # ADR audit report
│ ├── ADR-001-IMMUTABILITY.md # immutability principle
│ ├── ADR-002-EFFECT_FIVE_LAYER.md # five-layer Effect architecture
│ ├── ADR-003-EFFECT_STANDARDIZATION.md # Effect standardization
│ ├── ADR-004-DI_RUN_RETURN.md # Injector.run return value
│ ├── ... (35 ADRs, 001-035) # see adr/README.md for full index
│
├── guides/ # developer guides (74 docs, incl. README index)
│ ├── README.md # guide index (45 lines)
│ ├── reference/ # quick reference, glossary, testing, repo layout
│ │ ├── README.md # reference index (20 lines)
│ │ ├── 01_QUICK_REFERENCE.md # quick reference (491 lines)
│ │ ├── 02_DEVELOPER_CHEATSHEET.md # developer cheat sheet (680 lines)
│ │ ├── 03_GLOSSARY.md # glossary v2.9 (944 lines)
│ │ ├── 04_TESTING_STRATEGY.md # testing strategy (188 lines)
│ │ ├── 05_RUNBOOK_REGISTRY.md # run/test command registry (353 lines)
│ │ ├── 06_REPO_LAYOUT.md # repo layout and artifact policy (103 lines)
│ │ ├── 07_PACKAGE_METADATA_POLICY.md # package metadata policy (253 lines)
│ │ ├── 08_CLI_CONFIG_PRECEDENCE.md # CLI config precedence (107 lines)
│ │ ├── 09_AUTONOMOUS_EXECUTION.md # autonomous execution protocol (128 lines)
│ │ └── 10_IDE_TOOLING.md # IDE tooling alignment (PyCharm + Ruff + Mypy) (111 lines)
│ ├── design/ # design and doc standards
│ │ ├── README.md # design index (12 lines)
│ │ ├── 01_DESIGN_STYLE_GUIDE.md # design style guide (519 lines)
│ │ └── 02_GUIDE_ORGANIZATION.md # guide structure and split rules (67 lines)
│ ├── usage/ # usage and migration
│ │ ├── README.md # usage index (13 lines)
│ │ ├── 01_CODE_EXAMPLES.md # code examples SSOT (1790 lines)
│ │ ├── 02_MIGRATION_GUIDE.md # migration guide (1030 lines)
│ │ └── 03_ENTERPRISE_POSITIONING.md # enterprise positioning (324 lines)
│ ├── fp/ # functional programming
│ │ ├── README.md # fp index (11 lines)
│ │ └── 01_MONAD_DECISION.md # monad selection guide (186 lines)
│ ├── perf/ # performance
│ │ ├── README.md # perf index (175 lines)
│ │ ├── 01_BENCHMARKS.md # benchmark guide (368 lines)
│ │ ├── 02_RESOURCE_LIMITS_TUNING.md # resource limits tuning (343 lines)
│ │ └── 03_METRICS_AGGREGATION.md # metrics aggregation (484 lines)
│ ├── data-platform/ # data platform guide (41 docs, incl. README index)
│ │ ├── README.md # data platform index (76 lines)
│ │ ├── 00_INTRO/ # intro and orientation (2 docs)
│ │ │ ├── 01_FAST_READ.md # one-page orientation (131 lines)
│ │ │ └── 02_OVERVIEW.md # positioning, architecture, principles (748 lines)
│ │ ├── 01_DSL.md # DSL contract + minimal execution (395 lines)
│ │ ├── 02_METADATA_POLICY.md # metadata rules + validation order (241 lines)
│ │ ├── 03_ADAPTERS.md # adapter contract + parity (536 lines)
│ │ ├── 04_CONNECTORS/ # connectors and IO (12 docs)
│ │ │ ├── README.md # connectors index (41 lines)
│ │ │ ├── 01_DISTRIBUTED_COMPUTE.md # compute integrations + distributed execution (539 lines)
│ │ │ ├── 02_SCHEMA_CHECKPOINT.md # schema alignment + checkpointing (228 lines)
│ │ │ ├── 03_SQL_DOLPHINDB.md # SQL-first extraction + DolphinDB transforms (833 lines)
│ │ │ ├── 04_SOURCE_RESILIENCE_CHEATSHEET.md # source resilience cheat sheet (81 lines)
│ │ │ ├── 05_FUSION_ACCEPTANCE_CASES.md # multi-source fusion acceptance cases (125 lines)
│ │ │ ├── 06_MULTI_SINK_POC.md # multi-sink PoC (137 lines)
│ │ │ ├── 07_DB_OBJECT_STORE_POC.md # DB/object store PoC (165 lines)
│ │ │ ├── 09_RDBMS_DOLPHINDB_POC.md # RDBMS -> DolphinDB PoC (125 lines)
│ │ │ ├── 10_MULTI_SOURCE_FUSION_POC.md # multi-source fusion PoC (135 lines)
│ │ │ ├── 11_QUANT_DAILY_E2E.md # quant daily E2E (MySQL -> CDC/PIT -> DolphinDB factor -> CSV)
│ │ │ ├── 12_MEMMAP_POC.md # memmap IO PoC (NumPy memmap source/sink)
│ │ │ ├── 13_A_SHARE_MIDLOW_FREQ_POC.md # A-share mid/low frequency scenario
│ │ │ └── 14_CSV_OPTIONS.md # CSVOptions SSOT and engine mapping
│ │ ├── 05_PIT_CDC/ # PIT and CDC (8 docs)
│ │ │ ├── README.md # PIT/CDC index (34 lines)
│ │ │ ├── 01_FOUNDATIONS.md # PIT foundations and bootstrap (405 lines)
│ │ │ ├── 02_OPERATIONS_RECOVERY.md # PIT ops and recovery (367 lines)
│ │ │ ├── 03_CDC_MERGE_CHECKPOINT.md # CDC merge and checkpoint (578 lines)
│ │ │ ├── 04_PIT_QUERY_FAILURES.md # PIT query and failures (296 lines)
│ │ │ ├── 05_RDBMS_CDC_PIT_POC.md # RDBMS CDC -> PIT PoC (99 lines)
│ │ │ ├── 06_MULTI_SOURCE_PIT_POC.md # multi-source PIT PoC (102 lines)
│ │ │ └── 07_BINLOG_CDC_PIT_POC.md # binlog CDC -> PIT PoC (118 lines)
│ │ ├── 06_GOVERNANCE_OBSERVABILITY.md # governance, audit, lineage
│ │ ├── 07_OPERATIONS/ # operations runbook (7 docs)
│ │ │ ├── README.md # operations index (25 lines)
│ │ │ ├── 01_PLATFORM_BASELINE.md # KPIs/SLOs and registry promotion (562 lines)
│ │ │ ├── 02_PERFORMANCE_BACKFILL.md # performance and backfill (236 lines)
│ │ │ ├── 03_GOVERNANCE_COMPLIANCE.md # governance and compliance (574 lines)
│ │ │ ├── 04_RELIABILITY_INTEGRATION.md # reliability and integration (1225 lines)
│ │ │ ├── 05_OPERATIONAL_CHECKLIST.md # operational checklist (240 lines)
│ │ │ └── 06_INCIDENT_TEMPLATE.md # incident template (minimal) (80 lines)
│ │ ├── 08_BI_CONSUMPTION.md # BI/semantic layer and consumption
│ │ ├── 09_STREAMING_REALTIME.md # streaming and real-time
│ │ ├── 10_FEATURE_STORE_ML.md # feature store and ML
│ │ ├── 11_DATA_APIS_SHARING.md # data APIs and sharing
│ │ ├── 12_INTEGRATION_RECOMMENDATIONS.md # integration recommendations
│ │ ├── 13_SPEC_PLAN_RUNNER.md # spec/plan/runner architecture and SSOT coverage
│ │ ├── 14_DOMAIN_MODELING.md # data and business domain modeling
│ │ ├── 15_REFERENCE_SERVICES.md # reference services (calendar, symbology, universe)
│ │ └── 90_APPENDIX.md # appendices and examples
├── planning/ # planning docs (5 docs, incl. README index)
│ ├── README.md # planning overview
│ └── 00/
│   ├── 01_ECOSYSTEM_PLAN.md # ecosystem plan (monorepo + extensions)
│   ├── 02_SSOT_ALIGNMENT_CHECKLIST.md # alignment checklist
│   ├── 03_CLOSED_LOOP_CHECKLIST.md # closed-loop completion checklist
│   └── 04_FULL_PICTURE_PROGRESS.md # full-picture map + progress ledger
```

---

## Document Conventions

- Version History tables use **Date only** (`YYYY-MM-DD`), newest first.
- Version History entries record **minor versions only** (`X.Y`); roll fixes into the minor entry.
- Change Log and Recent Updates tables use **Date only**, newest first.
- All SSOT docs are registered in [REGISTRY.md](REGISTRY.md); Doc IDs are canonical.
- Numeric file prefixes are local ordering only; never renumber to insert new docs.
- Use a single numeric prefix in file names (`NN_TITLE.md`); do not duplicate numeric prefixes inside `NN_` folders.

---

## Core Design Documents

### Project Status

**[core/00/00_STATUS.md](core/00/00_STATUS.md)**

Project status overview, suitable for project managers and new team members.


### Series 00 - Quick Start - 2 Docs

**00.01**: [core/00/01_QUICK_START.md](core/00/01_QUICK_START.md)

- 5-minute quick start
- Complete API reference
- Basic examples

**00.02**: [core/00/02_EXAMPLES_FAQ.md](core/00/02_EXAMPLES_FAQ.md)

- FastAPI integration example
- Runnable core examples: `examples/core/basic_di.py`, `examples/core/async_di.py`
- Multi-threaded/async examples
- Performance benchmarks
- FAQ

- **Best for**: new users, fast onboarding
- **Counts**: see Document Statistics


### Series 01 - Architecture Design - 2 Docs

**01.01**: [core/01/01_LAYERS_DSL.md](core/01/01_LAYERS_DSL.md)

- DSL layer design
- Five-layer Effect architecture
- Data flow design

**01.02**: [core/01/02_CONCURRENCY_GRAPH.md](core/01/02_CONCURRENCY_GRAPH.md)

- Concurrency model (single-threaded/multi-threaded/async)
- DependencyGraph algorithms
- Topological sorting

- **Best for**: architects, deep understanding
- **Counts**: see Document Statistics


### Series 02 - Type System - 2 Docs

**02.01**: [core/02/01_CORE_TYPES_SPEC.md](core/02/01_CORE_TYPES_SPEC.md)

- Result[E, T] (Layer 0)
- Effect[R, E, T] (Layer 1)
- Computation[R, E, T] (Layer 2)
- Injector (Layer 4)

**02.02**: [core/02/02_ADVANCED_TYPES.md](core/02/02_ADVANCED_TYPES.md)

- Type constraints and generic rules
- **§5.1.1 Centralized TypeVar management** (registry + Rule of Three)
- Covariance limited to read-only views
- Variance decision tree

- **Best for**: type system enthusiasts, functional programming
- **Counts**: see Document Statistics


### Series 03 - Implementation Guide - 5 Docs

**03.01**: [core/03/01_CORE_TYPES_IMPLEMENTATION.md](core/03/01_CORE_TYPES_IMPLEMENTATION.md)

- exceptions, result, effect, computation
- Core type system implementation

**03.02**: [core/03/02_DI_SYSTEM.md](core/03/02_DI_SYSTEM.md)

- graph, injector, thread_safe, async
- Dependency injection system implementation
- **GraphStatistics**: observability data object (ADR-011)

**03.03**: [core/03/03_UTILITIES.md](core/03/03_UTILITIES.md)

- scope, lazy, registry
- Utility class implementation

**03.04**: [core/03/04_HOOKS_PLUGINS.md](core/03/04_HOOKS_PLUGINS.md)

- hooks, opentelemetry plugin (extension-only)
- Extension mechanism implementation

**03.05**: [core/03/05_TESTING.md](core/03/05_TESTING.md)

- Failure scenario tests (P1-5)
- Performance benchmark tests (P1-6)
- Integrity checks

- **Best for**: developers, implementation reference
- **Counts**: see Document Statistics


### Series 04 - Advanced Features - 2 Docs

**04.01**: [core/04/01_COMPILATION_CACHE.md](core/04/01_COMPILATION_CACHE.md)

- Progressive compilation (ADR-013)
- GlobalCache (ADR-016)
- Performance optimization

**04.02**: [core/04/02_LIFECYCLE_DIAGNOSTICS.md](core/04/02_LIFECYCLE_DIAGNOSTICS.md)

- Constructor injection (ADR-006)
- Lazy[T] circular dependencies
- Lifecycle protocol
- Diagnostics enhancements

- **Best for**: advanced users, performance optimization
- **Counts**: see Document Statistics


### 05 - Implementation Guide

**[core/05/01_IMPLEMENTATION_GUIDE.md](core/05/01_IMPLEMENTATION_GUIDE.md)**

- Phase 1: MVP (10 days)
- Phase 2: core features (15 days)
- Phase 3: advanced features (8 days)
- Phase 4: production readiness (5 days)
- Quality gates
- Risk mitigation
- **Appendix A: Observability implementation guide** (ADR-011)

**Continued**:
- **Appendix B: Type system implementation guide** (centralized type management)

**Best for**: project managers, development teams


### Series 06 - Optimization and Policy - 2 Docs

**06.01**: [core/06/01_OPTIMIZATION_STRATEGY.md](core/06/01_OPTIMIZATION_STRATEGY.md)

- Performance budget and optimization gates
- Profile-first strategy and safety constraints

**06.02**: [core/06/02_POLICY_ENGINE.md](core/06/02_POLICY_ENGINE.md)

- Policy engine model and evaluation order
- Compatibility and parity enforcement

- **Best for**: platform owners, policy governance
- **Counts**: see Document Statistics

---

## Architecture Decision Records - ADR

### ADR Index and Reading Guide

**Content**: Complete index of 35 ADRs (34 Accepted / 0 Draft / 1 Superseded), categorized by P0/P1/P2 (see [adr/README.md](adr/README.md)).

**Reading path**:

- By priority: P0 → P1 → P2
- By topic: see topic groups in [adr/README.md](adr/README.md)

**Supporting artifacts**:

- [adr/ADR_INDEX.md](adr/ADR_INDEX.md) - ADR reading order SSOT
- [adr/ADR_DEPENDENCY_MAP.md](adr/ADR_DEPENDENCY_MAP.md) - ADR dependency map
- [adr/ADR_AUDIT_REPORT.md](adr/ADR_AUDIT_REPORT.md) - ADR audit report and SSOT alignment review

**Best for**: architects, full understanding of architectural decisions

---

## Developer Guides

| Document                                                                                                 | Purpose                                                           | Priority |
| -------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | -------- |
| [guides/reference/01_QUICK_REFERENCE.md](guides/reference/01_QUICK_REFERENCE.md) | Quick reference card | P1 |
| [guides/reference/06_REPO_LAYOUT.md](guides/reference/06_REPO_LAYOUT.md) | Repo layout and artifact policy | P2 |
| [guides/usage/03_ENTERPRISE_POSITIONING.md](guides/usage/03_ENTERPRISE_POSITIONING.md) | Enterprise positioning and extensibility | P2 |
| [guides/fp/01_MONAD_DECISION.md](guides/fp/01_MONAD_DECISION.md) | Monad selection and boundaries | P2 |
| [guides/data-platform/README.md](guides/data-platform/README.md)                                         | Data platform guide (split index)                                 | P2 |
| [guides/design/02_GUIDE_ORGANIZATION.md](guides/design/02_GUIDE_ORGANIZATION.md) | Guide structure and split rules | P2 |
| [guides/reference/03_GLOSSARY.md](guides/reference/03_GLOSSARY.md) | **Glossary v2.9** (DRY optimized) | P0 |
| [guides/usage/01_CODE_EXAMPLES.md](guides/usage/01_CODE_EXAMPLES.md) | **Code examples SSOT** | P1 |
| [guides/perf/01_BENCHMARKS.md](guides/perf/01_BENCHMARKS.md) | Benchmark specification | P2 |
| [guides/reference/02_DEVELOPER_CHEATSHEET.md](guides/reference/02_DEVELOPER_CHEATSHEET.md) | Developer cheat sheet | P2 |
| [guides/usage/02_MIGRATION_GUIDE.md](guides/usage/02_MIGRATION_GUIDE.md) | Migration guide | P2 |
| [guides/design/01_DESIGN_STYLE_GUIDE.md](guides/design/01_DESIGN_STYLE_GUIDE.md) | **Design style guide v1.24** (Doc ID rules, single-prefix naming, Mermaid label lint script, GitLab line-break + table + metadata rules) | P2 |

---

## Planning Documents

| Document                                                                                                                   | Purpose                                    | Status | Notes |
| -------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | ------ | ----- |
| [planning/00/01_ECOSYSTEM_PLAN.md](planning/00/01_ECOSYSTEM_PLAN.md)                                                       | Monorepo layout, core boundary, extension panorama | Active | Approved (Architecture Committee) |
| [planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md](planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md)                                   | SSOT baseline and alignment checklist | Active | Aligned |
| [planning/00/03_CLOSED_LOOP_CHECKLIST.md](planning/00/03_CLOSED_LOOP_CHECKLIST.md)                                         | Closed-loop completion checklist and boundaries | Active |  |
| [planning/00/04_FULL_PICTURE_PROGRESS.md](planning/00/04_FULL_PICTURE_PROGRESS.md)                                         | Full-picture architecture map and progress ledger | Active | Progress tracking |
| [planning/README.md](planning/README.md)                                                                                   | Planning overview and entry point | Active | Index |

---

## Role-Based Reading Guide

### Project Managers

1. [core/00/00_STATUS.md](core/00/00_STATUS.md) - Understand overall project status
2. [planning/00/01_ECOSYSTEM_PLAN.md](planning/00/01_ECOSYSTEM_PLAN.md) - Ecosystem scope and monorepo plan
3. [planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md](planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md) - SSOT alignment status and checklist
4. [planning/00/03_CLOSED_LOOP_CHECKLIST.md](planning/00/03_CLOSED_LOOP_CHECKLIST.md) - Closed-loop completion status
5. [planning/00/04_FULL_PICTURE_PROGRESS.md](planning/00/04_FULL_PICTURE_PROGRESS.md) - Full-picture map + progress ledger
6. [core/05/01_IMPLEMENTATION_GUIDE.md](core/05/01_IMPLEMENTATION_GUIDE.md) - Implementation plan

**Time**: 1 hour


### Architects

1. [adr/README.md](adr/README.md) - All ADR index and reading guide
2. [core/01/01_LAYERS_DSL.md](core/01/01_LAYERS_DSL.md) - Architecture design (layers and DSL)
3. [core/01/02_CONCURRENCY_GRAPH.md](core/01/02_CONCURRENCY_GRAPH.md) - Architecture design (concurrency and graph algorithms)
4. [core/02/01_CORE_TYPES_SPEC.md](core/02/01_CORE_TYPES_SPEC.md) - Type system (core types)
5. [core/02/02_ADVANCED_TYPES.md](core/02/02_ADVANCED_TYPES.md) - Type system (advanced types)
6. Series 03-06 - Implementation, advanced features, optimization, policy (03.01-06.02)

**Time**: 4-5 hours


### Developers

1. [guides/reference/01_QUICK_REFERENCE.md](guides/reference/01_QUICK_REFERENCE.md) - Quick start
2. [core/00/01_QUICK_START.md](core/00/01_QUICK_START.md) - Full API
3. [core/00/02_EXAMPLES_FAQ.md](core/00/02_EXAMPLES_FAQ.md) - Examples and FAQ
4. [core/03/01_CORE_TYPES_IMPLEMENTATION.md](core/03/01_CORE_TYPES_IMPLEMENTATION.md) - Core types implementation
5. [core/03/02_DI_SYSTEM.md](core/03/02_DI_SYSTEM.md) - DI system implementation
6. [guides/usage/01_CODE_EXAMPLES.md](guides/usage/01_CODE_EXAMPLES.md) - Code examples SSOT
7. [guides/reference/03_GLOSSARY.md](guides/reference/03_GLOSSARY.md) - Terminology standards v2.9 (DRY optimized, Success/Failure, dep/ctx, R/E/T, FAQ)

**Time**: 3-4 hours


### New Users

1. [guides/reference/01_QUICK_REFERENCE.md](guides/reference/01_QUICK_REFERENCE.md) - 5-minute overview
2. [core/00/01_QUICK_START.md](core/00/01_QUICK_START.md) - Quick start
3. [core/00/02_EXAMPLES_FAQ.md](core/00/02_EXAMPLES_FAQ.md) - Working examples
4. [core/01/01_LAYERS_DSL.md](core/01/01_LAYERS_DSL.md) - Understand the architecture

**Time**: 1-2 hours

---

## Document Statistics

| Category                   | Files  | Total Lines | Notes                                                                                                                                           |
| -------------------------- | ------ | ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Core design (core/) | 18 | 10799 | Project Status + Series 00 (2 docs), Series 01 (2 docs), Series 02 (2 docs), Series 03 (5 docs), Series 04 (2 docs), Series 05 (1 doc), Series 06 (2 docs) + core/README index |
| ADR (adr/) | 41 | 12972 | 36 ADRs + README + template + audit report + index/dependency map |
| Developer guides (guides/) | 76 | 26521 | Quick reference, glossary, code examples, benchmark guide (3 docs), data-platform split, guide organization, etc. + guides/README index |
| Planning docs (planning/) | 6 | 1789 | Ecosystem plan + alignment checklist + closed-loop checklist + progress ledger + README + next actions |
| **Active docs total** | **141** | **52081** | **Complete design system, production-ready** |

---

## Key Highlights

### Technical Highlights

- **36 ADRs registered** (35 Accepted / 0 Draft / 1 Superseded)
- **Five-layer Effect architecture** (DSL → Effect → Computation → Registry/Scope → Injector)
- **Three-level concurrency model** (single-threaded/multi-threaded/async)
- **Progressive compilation** (performance targets in guides/perf/01_BENCHMARKS.md, ADR-013)
- **Complete type safety** (Effect Monad + Result Monad)
- **R/E/T naming conventions** (ADR-009 + glossary)
- **"Return, Don't Print" strategy** (ADR-011: framework returns data, users control output)

**Continued**:
- **Python 3.6-3.13 compatibility** (graphlib backport)

### Quality Highlights

- **Data platform guide split completed** (see Document Statistics)
- **Clear directory structure** (4 subdirectories: core/, adr/, guides/, planning/)
- **Terminology standardized** ([guides/reference/03_GLOSSARY.md](guides/reference/03_GLOSSARY.md) v2.9 DRY optimized, R/E/T unified, Success/Failure, dep/ctx separation)
- **Code examples SSOT** ([guides/usage/01_CODE_EXAMPLES.md](guides/usage/01_CODE_EXAMPLES.md) unified management)
- **Style guide v1.24** (Doc ID rules, single-prefix naming, Mermaid label lint script, GitLab line-break + table + metadata rules)
- **Benchmark system** ([guides/perf/01_BENCHMARKS.md](guides/perf/01_BENCHMARKS.md), pytest-benchmark + 9 tests)
- **Code comment optimization** (15-28% comment ratio, redundancy removed)

**Continued**:
- **Planning docs active** ([planning/00/01_ECOSYSTEM_PLAN.md](planning/00/01_ECOSYSTEM_PLAN.md) + [planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md](planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md) + [planning/00/03_CLOSED_LOOP_CHECKLIST.md](planning/00/03_CLOSED_LOOP_CHECKLIST.md) + [planning/00/04_FULL_PICTURE_PROGRESS.md](planning/00/04_FULL_PICTURE_PROGRESS.md))

---

## Project Status

### Completed

- [X] 36 ADRs registered (35 Accepted / 0 Draft / 1 Superseded)
- [X] Core architecture design
- [X] Type system design
- [X] Core + Tier 2 extensions implemented; Tier 3 integrations implemented (web/db/cloud/stream adapters); Tier 4 extensions implemented (distributed/dataframe/reactive/events/saga); Tier 5 enterprise scenarios implemented (dataeng/governance/ai/api)
- [X] Tests green (1437 passed, 1 deselected; zero skipped), 96.52% line coverage (py313 local; matrix logs py36-py313)
- [X] Advanced feature design
- [X] Implementation plan defined

**Continued**:
- [X] Full documentation complete (see Document Statistics)
- [X] Directory structure reorganized (4 subdirectories)
- [X] All document optimization tasks (7/7)

Optimization checklist:
  - [X] Code examples SSOT ([guides/usage/01_CODE_EXAMPLES.md](guides/usage/01_CODE_EXAMPLES.md))
  - [X] Terminology unified R/E/T (100% migrated)
  - [X] Long document split (15 core docs, 00/01/02/04 series split complete)
  - [X] ADR numbering checks (added numbering notes)
  - [X] Diagram captions (47 Mermaid diagrams)
  - [X] Benchmark system redesign ([guides/perf/01_BENCHMARKS.md](guides/perf/01_BENCHMARKS.md) + 02/03)
  - [X] Code comment optimization (15-28% comment ratio)

**Continued**:
- [X] Style guide update (v1.24: Doc ID rules, single-prefix naming, Mermaid label lint script, GitLab line-break + table + metadata rules)
- [X] Planning docs active (ecosystem plan + SSOT alignment checklist)

### Ongoing / Next

- [OK] Benchmark validation and baseline refresh (2026-02-19, see [guides/perf/01_BENCHMARKS.md](guides/perf/01_BENCHMARKS.md))
- [OK] ADR-034/ADR-035 parity + determinism gates (tests + policy registry (`di_effect_data/policy/registry.toml`) sync)
- [ ] Release prep (publish packages pending; version + changelog done)

---

## Recent Updates

Note: Some entries mention skipped tests from the legacy env-gated regime; zero-skip policy is now enforced (stubs default).

| Date        | Change                                                                                                                                                                                |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-02-19 | Complete performance optimization (10.0): O(1) cycle detection, enhanced metrics, MetricsAggregator, ResourceLimits; redesign benchmark system from first principles (pytest-benchmark + versioned baselines + regression detection); add ADR-036 Resource Limits Placement |
| 2026-02-09 | Add var layout guard (SSOT-27) + document artifact taxonomy and var strictness. |
| 2026-02-08 | Add data-platform evidence snapshots, dataset identity validation, and artifact hygiene smoke. |
| 2026-02-08 | Refresh next actions (data-platform gate + artifact hygiene) |
| 2026-02-08 | Fix SSOT path references in spec/plan/runner and ecosystem plan |
| 2026-02-08 | Align planning checklists, registry statuses, and SSOT references |
| 2026-02-08 | Add cross-scenario asset identity contract + runbook gate guidance |
| 2026-02-08 | Expand data-platform overview + add package build target sync/check (RUN-08/RUN-67) |
| 2026-02-08 | Enforce Status + Last Updated/Date in SSOT metadata + style guide v1.24 |
| 2026-02-08 | Add SSOT metadata lint (Reference map required) + style guide v1.23 |
| 2026-02-08 | Add markdown structure lint (table consistency + heading hierarchy) + style guide v1.22 |
| 2026-02-08 | Matrix smoke run py36-py313 green (1437 passed, 1 deselected) + expand thematic break lint (style guide v1.21) |
| 2026-02-07 | Refresh benchmark baseline on Python 3.13 (var/benchmarks + benchmarks/baseline.json) |
| 2026-02-05 | Add RunContext contract + run.context.required policy key; propagate to pipeline/export and update data-platform docs |
| 2026-02-05 | Extend domain modeling with universe construction + constraint automation and reference services validation rules |
| 2026-02-05 | Extend domain modeling with unified instrument schema (equity/etf/future/option/fx/crypto) and primary/secondary frequency coverage |
| 2026-02-05 | Add reference services SSOT (calendar/symbology/universe/derivatives chains) |
| 2026-02-05 | Add CSVOptions SSOT (connectors) and enforce RunContext references in DSL/Spec/Runner |
| 2026-02-05 | Add data-platform domain modeling SSOT (RunContext, PIT semantics, calendar/symbology/universe, derivatives, intraday, CSV options baseline) |
| 2026-02-05 | Centralize CSV char normalization in core, reuse optional string normalization in stdlib headers; standardize Allure suite hierarchy (layer/component/module) |
| 2026-02-05 | Normalize delimiter validation across core/stdlib, remove unused attrs slot flag, refresh matrix logs (1354 passed, zero skipped) |
| 2026-02-05 | Add Stage 5 feature store PoC (training snapshot → features → online publish → training dataset) + feature store guide evidence |
| 2026-02-05 | Remove pytest fixture rewrite warning and structlog UTC deprecation; refresh Allure single-file report |
| 2026-02-05 | Extend Stage 4 compliance PoC with audit events (access/redaction/budget) and document evidence |
| 2026-02-05 | Matrix run py36-py313 green (1354 passed, zero skipped) + Allure single-file report refreshed |
| 2026-02-05 | Add streaming backpressure ratio signal + Stage 3 PoC evidence; extend monitoring helper and tests |
| 2026-02-04 | Add data API contract helper + extend Stage 2 governance PoC with BI/data API contracts, DataHub payloads, data map view |
| 2026-02-04 | Add BI contract helper + register `bi.*` metadata keys; extend Stage 2 governance PoC/test; sync policy appendix |
| 2026-02-04 | Normalize observability metric labels (dependency/computation) + add compile/cache metadata to benchmarks |
| 2026-02-04 | Matrix run py36-py313 green (zero skips) + Allure single-file report generated via py313 |
| 2026-02-04 | Enforce zero-skip policy in status/docs; integration tests default to stubs (`DI_EFFECT_IT_REAL=1` enables real connectors) |
| 2026-02-04 | Standardize CSV read/write defaults (quoting none + escapechar), centralize CSV utils, and document csv.* params |
| 2026-02-04 | Add Redis snapshot PoC + docs + smoke test; extend Stage 0 evidence (1318 passed, 9 skipped) |
| 2026-02-04 | Refactor quant daily E2E IO manager to reuse dataeng connectors; tests (1318 passed, 9 skipped) |
| 2026-02-03 | Add data-platform IO connectors (S3/OSS/FTP/Redis/RDBMS) via dataeng + object store ingestion PoC; extend stage0 evidence |
| 2026-02-03 | Default orchestration exports to strict validation; add strict pipeline spec lint to catch redundant edges |
| 2026-02-03 | Remove `etl`/`io_pipeline`/`etl_fanout` shortcuts; canonicalize `run_pipeline_with_io` + inferred edges in PoCs/docs; refresh tests |
| 2026-02-02 | Refresh matrix logs (py36-py313) after updating py36 env resolution; tests passed (see var/reports/tests) |
| 2026-02-02 | Add stream vs table checkpoint consistency rules + PoC validation; tests (1081 passed, 8 skipped) |
| 2026-02-02 | Add binlog CDC routing step (table -> merge fan-out) to clarify sink mapping; tests (1081 passed, 8 skipped) |
| 2026-02-02 | Add binlog stream checkpoint (resume cursor) to multi-table CDC PoC; tests (1081 passed, 8 skipped) |
| 2026-02-02 | Extend binlog CDC PoC to multi-table (orders/customers) with per-table zippers + checkpoints; tests (1081 passed, 8 skipped) |
| 2026-02-02 | Normalize binlog file/pos into `source_seq`; checkpoint emits binlog metadata; tests (1081 passed, 8 skipped) |
| 2026-02-02 | Attach binlog CDC metrics + checkpoint into payload/Allure evidence; tests (1081 passed, 8 skipped) |
| 2026-02-02 | Extend binlog CDC PoC with metrics output (ops/lag/table counts); tests (1081 passed, 8 skipped) |
| 2026-02-02 | Consolidate example IO helpers (require/resolve_db_path/write_csv/json/jsonl) to enforce SSOT/DRY; tests (1081 passed, 8 skipped) |
| 2026-02-02 | Add binlog CDC -> PIT PoC + docs + smoke test; tests (1081 passed, 8 skipped) |
| 2026-02-02 | Refactor CDC/PIT PoC to reuse shared CDC utilities; tests (1080 passed, 8 skipped) |
| 2026-02-01 | Add multi-source PIT PoC + docs + smoke test; tests (1080 passed, 8 skipped) |
| 2026-02-01 | Add multi-source fusion PoC + Allure metadata (env/categories/history) + faker optional tests; tests (1079 passed, 8 skipped) |
| 2026-02-01 | Add RDBMS CDC -> PIT zipper PoC + docs; tests (1070 passed, 9 skipped) |
| 2026-02-01 | Add RDBMS -> DolphinDB PoC (MySQL-style) + smoke tests; tests (1069 passed, 9 skipped) |
| 2026-02-01 | Remove MongoDB connector (use DolphinDB TextDB); add Aliyun OSS optional helpers; refresh optional requirements; tests (1078 passed, 8 skipped) |
| 2026-02-01 | Refine DB/object store PoC to use `etl` + `run_pipeline_with_io` snippet; harden polars optional tests; tests (1067 passed, 9 skipped) |
| 2026-02-01 | Add fan-out via shared outputs + `run_pipeline_with_io` support; refresh multi-sink PoC; tests (1066 passed, 10 skipped)                 |
| 2026-02-01 | Add `run_pipeline_with_io` shortcut + IO runner wrapper; tests (1062 passed, 10 skipped)                                                  |
| 2026-02-01 | Extend `etl` shorthand with builder options; tests (1060 passed, 10 skipped)                                                     |
| 2026-02-01 | Add `etl` shorthand + DSL doc alignment; restore module docstrings; tests (1059 passed, 10 skipped)                                   |
| 2026-02-01 | Add DB/object store PoC + IO runtime runner + tests (1058 passed, 10 skipped)                                                          |
| 2026-02-01 | Add multi-sink fan-out PoC + example + smoke test (1047 passed, 10 skipped)                                                                  |
| 2026-02-01 | Close remaining branch gaps; 100% coverage achieved (1046 passed, 10 skipped)                                                                   |
| 2026-02-01 | Fix Allure results pre-create + expand db connector coverage (1009 passed, 10 skipped)                                                        |
| 2026-02-01 | Expand dataframe/db/sql tests + structlog run (994 passed, 10 skipped)                                                                         |
| 2026-02-01 | Expand SQL helper tests (params/mode overrides) + docs/tests refresh (949 passed, 13 skipped)                                                    |
| 2026-02-01 | Add SQL runtime helpers for SqlExecutor (params/mode/runner) + docs/tests refresh (945 passed, 13 skipped)                                         |
| 2026-02-01 | Add SQLAlchemy SqlExecutor + SQL helper protocol + docs/tests refresh (938 passed, 13 skipped)                                                     |
| 2026-02-01 | Add CSV IO helpers + connector examples + env-gated integration/smoke scripts; refresh tests (919 passed)                                                               |
| 2026-02-01 | Add `require_optional` helper + WSGI demo service + WSGI smoke test; add tier/internal/BOM gates + policy runner; refresh tests (875 passed)                                 |
| 2026-02-01 | Refresh matrix logs (py36-py313) and regenerate Allure single-file report                                                                 |
| 2026-02-01 | Add governance (DataHub/OpenLineage) + event (Kafka/Postgres) adapters, refresh tests (870 passed)                                                                 |
| 2026-02-01 | Add data quality check catalog (row_count/schema/drift), update closed-loop checklist, refresh tests (836 passed)                                                                       |
| 2026-01-31 | Bump monorepo package versions to 0.3.0; refresh benchmarks + Allure; update alignment checklist and project status                                                                   |
| 2026-01-31 | Drop OpenAI legacy `ChatCompletion` adapter fallback; require `client.chat.completions.create`                                                                                       |
| 2026-01-31 | Remove re-exports from di-effect-ai/api/dataeng/governance package roots; enforce direct-module imports                                                                               |
| 2026-01-31 | Remove CircularDependencyError legacy alias; standardize on DependencyCycleError across docs and glossary                                                                              |
| 2026-01-31 | Refresh CODE_EXAMPLES metadata (version/date/line count) and guides index timestamp                                                                                                   |
| 2026-01-31 | Implement Tier 4 extensions (distributed/dataframe/reactive/events/saga), update roadmap and alignment checklist                                                                                         |
| 2026-01-31 | Fast-path hook suppression with no listeners; compilation speedup now 4.40x (PASS), tests 822                                                                                                |
| 2026-01-31 | Implement Tier 5 enterprise extensions (dataeng/governance/ai/api), refresh tests (822 passed)                                                                                                  |
| 2026-01-31 | Complete Tier 3 adapters (web/db/cloud/stream), update planning/checklist, refresh tests (822 passed)                                                                                         |
| 2026-01-31 | Expand Tier 3 helpers (web/db/cloud/stream context + transaction + boto3 optional)                                                                                         |
| 2026-01-31 | Add Tier 3 baseline packages (web/db/cloud/stream) and update ecosystem plan + alignment checklist                                                                                         |
| 2026-01-31 | Refresh matrix logs (py36-py313) and regenerate Allure single-file report                                                                                         |
| 2026-01-31 | Refresh SSOT docs, restore planning index, add Series 06 references, refresh document stats                                                                                         |
| 2026-01-29 | Update style guide: remove Mermaid label line breaks, add label lint script; normalize Mermaid labels across docs; refresh document stats                                                 |
| 2026-01-28 | Update project status: implementation complete, 10 packages, 488 tests, 100% coverage; align SSOT with monorepo baseline                                                                    |
| 2026-01-28 | Add boundary contracts, DSL boundaries, adapter golden export tests, metadata lint flow, lifecycle/budget additions, and reader paths; refresh stats                                   |
| 2026-01-28 | Add platform essentials, signal naming, data map quality checks, rename/access/ops templates, and release events; refresh document stats                                              |
| 2026-01-28 | Add data map metrics SSOT, impact report automation, snapshot schema, and cost KPI; refresh documentation stats                                                                           |
| 2026-01-28 | Consistency cleanup: sync style guide version label, clarify ThreadSafe/Async naming, normalize metadata line breaks, and fix config-doc links/line counts                               |
| 2026-01-28 | Further split data platform connectors/PIT/operations into sub-guides; update indexes, anchors, and counts                                                                             |
| 2026-01-28 | Align data platform Mermaid labels with design style guide (htmlLabels true, short labels)                                                                                             |
| 2026-01-28 | Split data platform guide into guides/data-platform/*, add guide organization index, update counts and indexes                                                                         |
| 2026-01-27 | Optimize data-platform guide: align retry budget example to StepSpec fields; update document stats                                                                    |
| 2026-01-27 | Optimize data-platform guide: add data-carry hook mapping, retry budget cap mapping, distributed cheat sheet; update document stats                                   |
| 2026-01-27 | Optimize data-platform guide: add data-carry decision impact table and distributed cheat sheet; update document stats                                                 |
| 2026-01-27 | Optimize data-platform guide: add data-carry impact on observability table; update document stats                                                                     |
| 2026-01-27 | Optimize data-platform guide: add data-carry flowchart and retry-budget decision tree; update document stats                                                          |
| 2026-01-27 | Optimize data-platform guide: add data-carry decision rules and retry-cost-latency balance table; update document stats                                               |
| 2026-01-27 | Optimize data-platform guide: add data-carry examples and retry-budget defaults; update document stats                                                                |
| 2026-01-27 | Optimize data-platform guide: add data-carry mode cheat sheet and retry-budget notes; update document stats                                                           |
| 2026-01-27 | Optimize data-platform guide: add distributed step config examples and Polars-Arrow examples; update document stats                                                   |
| 2026-01-27 | Optimize data-platform guide: add locality config examples, retry config examples, compute selection checklist; update document stats                                 |
| 2026-01-27 | Optimize data-platform guide: add execution model and data locality extensions, migration runbook flowchart, connector error/retry mapping; update document stats     |
| 2026-01-27 | Optimize data-platform guide: expand cost/metrics/self-service portal/connector/migration sections; fix replay mixed lines in Appendix A table; update document stats |
| 2026-01-27 | Optimize data-platform guide: add replay test tiers and artifact requirements; update document stats                                                                  |
| 2026-01-27 | Optimize data-platform guide: add security and compliance baseline; update document stats                                                                             |
| 2026-01-27 | Optimize data-platform guide: add reconciliation strategy and report template; update document stats                                                                  |
| 2026-01-27 | Optimize data-platform guide: add data contract change process and compatibility rules; update document stats                                                         |
| 2026-01-27 | Optimize data-platform guide: expand other focus areas and sequential rollout; update document stats                                                                  |
| 2026-01-27 | Optimize data-platform guide: add minimal DSL template, orchestration consistency, lineage/quality loop, and other expansions; update document stats                  |
| 2026-01-27 | Optimize data-platform guide: add PIT recovery reconciliation checklist and notification templates; update document stats                                             |
| 2026-01-27 | Optimize data-platform guide: add PIT recovery acceptance criteria and audit templates; update document stats                                                         |
| 2026-01-27 | Optimize data-platform guide: add PIT recovery consistency test checklist and replay parameter examples; update document stats                                        |
| 2026-01-27 | Optimize data-platform guide: add PIT replay parameter templates and cross-system consistency rules; update document stats                                            |
| 2026-01-27 | Optimize data-platform guide: add PIT orchestration recovery mapping; update document stats                                                                           |
| 2026-01-27 | Optimize data-platform guide: add PIT upgrade path and change checklist; update document stats                                                                        |
| 2026-01-27 | Optimize data-platform guide: add PIT ops strategy and responsibility/risk controls; update document stats                                                            |
| 2026-01-27 | Align Appendix A mirror wording; fix ADR-034/035/AUDIT and data-platform guide references; update document stats                                                      |
| 2026-01-27 | Optimize data-platform guide: add PIT lifecycle flowchart and capacity heuristics; update document stats                                                              |
| 2026-01-27 | Optimize data-platform guide: add PIT production merge template and capacity/retention planning expansion; update document stats                                      |
| 2026-01-27 | Optimize data-platform guide: add partitioning strategy and batch write guidance, align DolphinDB syntax; update document stats                                       |
| 2026-01-27 | Optimize data-platform guide: normalize DolphinDB snippet syntax and descriptions; update document stats                                                              |
| 2026-01-27 | Optimize data-platform guide: optimize Mermaid layout, align PIT query symbols; update document stats                                                                 |
| 2026-01-27 | Align Appendix A mirror (extension package maintenance), align ADR-034/035/AUDIT and guide references; update document stats                                                          |
| 2026-01-27 | Unify `obs.volume.min/max` expression into split keys; update document stats                                                                                                          |
| 2026-01-27 | Clarify `audit.degraded` as signal (metrics + event); refresh document stats                                                                                                          |
| 2026-01-27 | Optimize data-platform guide: tabulate runtime context fields; update document stats                                                                                  |
| 2026-01-27 | Optimize data-platform guide: improve adapter test matrix line breaks and readability; update document stats                                                          |
| 2026-01-27 | Optimize data-platform guide: tabulate extension package list; update document stats                                                                                  |
| 2026-01-27 | Optimize data-platform guide: tabulate recommended key list; update document stats                                                                                    |
| 2026-01-27 | Align KPI names and thresholds, deduplicate result strategy; refresh observability tech stack description; update document stats                                                      |
| 2026-01-27 | Clarify audit events and registry boundary (event name is signal, payload keys align namespace); update document stats                                                                |
| 2026-01-27 | Optimize data-platform guide: structure recommended integrations and execution rules; update document stats                                                           |
| 2026-01-27 | Align quality metric naming (`quality.pass`) with metric table; update document stats                                                                                                 |
| 2026-01-27 | Add SLO metric/threshold boundary note (metrics are signals, thresholds are metadata); update document stats                                                                          |
| 2026-01-27 | Optimize data-platform guide: tabulate optional adapter hooks; update document stats                                                                                  |
| 2026-01-27 | Optimize data-platform guide: improve orchestration mapping table line breaks and readability; update document stats                                                  |
| 2026-01-27 | Clarify metric naming and registry boundary: metric names are signals, not metadata keys; update document stats                                                                       |
| 2026-01-27 | Unify data platform metric naming: separate SLO thresholds from metric names, add CDC lag metrics; update document stats                                                              |
| 2026-01-27 | Update ADR_AUDIT_REPORT: move structlog classification to extensions/caller; refresh document stats                                                                                   |
| 2026-01-27 | Optimize data-platform guide: improve replay mapping table line breaks and partition notes; update document stats                                                     |
| 2026-01-27 | Optimize data-platform guide: tabulate policy mapping, restructure sections; update document stats                                                                    |
| 2026-01-27 | Refresh index and core status timestamps; recompute document stats                                                                                                                    |
| 2026-01-27 | Optimize data-platform guide: refine replay default breakdown, add structured hints; update document stats                                                            |
| 2026-01-27 | Optimize data-platform guide: minor terminology alignment (Rules/Notes naming); update document stats                                                                 |
| 2026-01-27 | Update stats: refresh ADR line counts, align active doc totals                                                                                                                        |
| 2026-01-27 | Optimize data-platform guide: structure permission model highlights, pool/parallel notes, YAML rules; update document stats                                           |
| 2026-01-27 | Align Data Platform DSL metadata keys: remove PipelineSpec `owner`, unify `ownership.team`/`catalog.*`/`governance.*`; update document stats                                          |
| 2026-01-27 | Optimize data-platform guide: bulletize responsibility matrix, structure ecosystem packages, improve Notes consistency; update document stats                         |
| 2026-01-27 | Fix BENCHMARK_SPEC report example fence and Raw Data description, clean translation snapshot references; refresh document stats                                                       |
| 2026-01-27 | Optimize data-platform guide: shorten Notes, clarify responsibility matrix and ecosystem package grouping; update document stats                                      |
| 2026-01-27 | Refresh document stats and index timestamps                                                                                                                                           |
| 2026-01-27 | Optimize data-platform guide: improve Mermaid node label clarity, structure Notes; update document stats                                                          |
| 2026-01-27 | Optimize data-platform guide: clarify items (extension contract, release model, audit fields, SLO upgrade path); update document stats                                |
| 2026-01-26 | Normalize BENCHMARK_SPEC raw data description; update document stats                                                                                                                  |
| 2026-01-26 | README index cleanup: unify update timestamps, dedupe index sections, correct ADR counts and navigation                                                                               |
| 2026-01-26 | Document rendering check (final/): Mermaid layout check passed (0 issues)                                                                                                            |
| 2026-01-26 | ADR audit: add ADR-030/031/032/033, update Scope/Cache/Compat/Graph Export, align index and dependency map, generate ADR snapshot                                                     |
| 2026-01-25 | ADR completion: add Assumptions/Non-Goals/Performance Targets/Architecture Boundary and unify constraints                                                                             |
| 2026-01-25 | Planning doc consolidation and implementation summary extraction (ADR-002/ADR-009/DEVELOPER_CHEATSHEET/ENTERPRISE_POSITIONING)                                                        |
| 2026-01-22 | Type system design complete (v2 clean) + ADR-009 created: TypeVar registry + Rule of Three, keep core library generality, 02.02 §5.1.1 + 05 Appendix B + ADR-009                      |
| 2026-01-22 | All doc optimization tasks 100% complete, production-ready                                                                                                                          |
| 2026-01-22 | Create ADR-011: observability strategy ("Return, Don't Print")                                                                                                                        |
| 2026-01-22 | Style guide v1.3: code block limit raised to 100 lines                                                                                                                                |
| 2026-01-22 | Planning doc consolidation (11 docs)                                                                                                                                                  |
| 2026-01-22 | Benchmark spec created ([guides/perf/01_BENCHMARKS.md](guides/perf/01_BENCHMARKS.md))                                                                                                         |
| 2026-01-22 | Diagram captions, ADR numbering notes, code comment optimization                                                                                                                      |
| 2026-01-22 | Terminology unified R/E/T (see [guides/reference/03_GLOSSARY.md](guides/reference/03_GLOSSARY.md)), code examples SSOT (see [guides/usage/01_CODE_EXAMPLES.md](guides/usage/01_CODE_EXAMPLES.md)), 00/01/02/04 series split       |
| 2026-01-22 | Directory structure reorganized (4 subdirectories)                                                                                                                                     |
| 2026-01-21 | Full rewrite based on the then 26 ADRs                                                                                                                                                |

---

## Related Resources

### Internal Resources

- [tox.ini](../../tox.ini) - Python 3.6-3.13 compatibility matrix (SSOT)
- [pyproject.toml](../../pyproject.toml) - Dependency configuration and version ranges (SSOT)

### External Resources

- [networkx docs](https://networkx.org/) - Graph algorithms library
- [graphlib docs](https://docs.python.org/3/library/graphlib.html) - Standard library graph algorithms
- [attrs docs](https://www.attrs.org/) - Data class library
- [pyrsistent docs](https://pyrsistent.readthedocs.io/) - Immutable data structures
- [OpenTelemetry docs](https://opentelemetry.io/) - Observability standards

---

## Next Actions

### Do Now

1. **Publish packages** - release all di-effect packages (v0.3.0)
2. **Release notes** - finalize changelog and announcement

### Short-Term Plan

1. **Publish packages** - release all di-effect packages (v0.3.0)
2. **Adoption assets** - enterprise rollout checklist + onboarding playbook


**Recommendation**: Start with [guides/reference/01_QUICK_REFERENCE.md](guides/reference/01_QUICK_REFERENCE.md).
