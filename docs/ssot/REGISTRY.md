# REGISTRY - Document Registry (SSOT)

- **Last Updated**: 2026-02-28
- **Status**: Active
- **Role**: SSOT registry
- **Owner**: Architecture Committee
- **Reference map**:
  [guides/data-platform/00_INTRO/02_OVERVIEW.md](guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao
  -> Fa -> Shu -> Yong)

## 1. Purpose

> **Section Goal**: Provide a single registry for all SSOT docs and prevent drift.

The registry assigns stable Doc IDs and is the only authoritative index. All indexes reference this
registry. New documents must be registered here before they are linked elsewhere.

---

## 2. Doc ID Scheme

> **Section Goal**: Define stable identifiers that do not change on rename.

| Code  | Domain        | Example         | Notes                       |
| ----- | ------------- | --------------- | --------------------------- |
| ROOT  | Root docs     | `DOC-ROOT-001`  | repo-level entries          |
| CORE  | Core design   | `DOC-CORE-001`  | runtime + core design       |
| ADR   | Decisions     | `DOC-ADR-001`   | ADRs keep their ADR numbers |
| GUIDE | Guides        | `DOC-GUIDE-001` | usage + best practices      |
| DATA  | Data platform | `DOC-DATA-001`  | guides/data-platform        |
| PLAN  | Planning      | `DOC-PLAN-001`  | roadmap + execution         |

Rules:

- Doc IDs are stable; never reuse or renumber them.
- File names may change, but Doc IDs remain fixed.
- Add new entries by appending to the relevant domain section.

---

## 2.1 Domain Map (Path Prefixes)

> **Section Goal**: Provide a single SSOT map from path prefixes to domains.

| Code  | Path Prefix           | Example                                       |
| ----- | --------------------- | --------------------------------------------- |
| ROOT  | (root)                | README.md                                     |
| CORE  | core/                 | core/00/01_QUICK_START.md                     |
| ADR   | adr/                  | adr/ADR-001-IMMUTABILITY.md                   |
| PLAN  | planning/             | planning/00/01_ECOSYSTEM_PLAN.md              |
| DATA  | guides/data-platform/ | guides/data-platform/00_INTRO/01_FAST_READ.md |
| GUIDE | guides/               | guides/reference/01_QUICK_REFERENCE.md        |

Rules:

- Longest prefix wins when multiple prefixes match.
- Add new aspects by appending a new row and registering the docs below.

---

## 3. Governance

> **Section Goal**: Enforce SSOT, MECE, and deterministic updates.

- Every document under `docs/ssot` must appear in this registry.
- Index files are views; they must not introduce new sources of truth.
- Prefer including Doc IDs or linking to this registry in index entries.
- Status values mirror each document's metadata (ADR: `Draft`/`Accepted`/`Superseded`; non-ADR:
  `Active`/`Complete`).
- `Index` and `Template` roles are navigational, not canonical.
- Do not auto-regenerate IDs; append new entries and preserve existing IDs.
- Naming rules are enforced by SSOT-02 in
  [guides/reference/05_RUNBOOK_REGISTRY.md](guides/reference/05_RUNBOOK_REGISTRY.md).

---

## 4. Registry

### 4.1 Root

| Doc ID       | Path                              | Role      | Status | Notes                                 |
| ------------ | --------------------------------- | --------- | ------ | ------------------------------------- |
| DOC-ROOT-001 | REGISTRY.md                       | Registry  | Active | Document registry and version history |
| DOC-ROOT-002 | NOTICE.md                         | Notice    | Active | License and attribution notices       |
| DOC-ROOT-003 | README.md                         | Index     | Active | Main entry point and navigation       |
| DOC-ROOT-004 | 00_STRUCTURE.md                   | Reference | Active | SSOT structure overview               |
| DOC-ROOT-005 | 00_HOW_TO_READ.md                 | Reference | Active | User guide for navigating SSOT        |
| DOC-ROOT-012 | 00_NEXT_STEPS_ROADMAP.md          | Planning  | Active | Future enhancements and roadmap       |
| DOC-ROOT-013 | 00_DEPLOYMENT_CHECKLIST.md        | Checklist | Active | Documentation portal deployment guide |
| DOC-ROOT-014 | 01_NEXT_STEPS_ROADMAP_APPENDIX.md | Appendix  | Active | Detailed roadmap appendix             |

### 4.2 Core

| Doc ID       | Path                                             | Role     | Status   | Notes                                 |
| ------------ | ------------------------------------------------ | -------- | -------- | ------------------------------------- |
| DOC-CORE-001 | core/00/01_QUICK_START.md                        | Spec     | Complete |                                       |
| DOC-CORE-002 | core/00/02_EXAMPLES_FAQ.md                       | Spec     | Complete |                                       |
| DOC-CORE-003 | core/00/00_STATUS.md                             | Spec     | Complete |                                       |
| DOC-CORE-025 | core/00/00_DOC_AUDIT.md                          | Audit    | Active   | Doc freshness report                  |
| DOC-CORE-004 | core/01/01_LAYERS_DSL.md                         | Spec     | Complete |                                       |
| DOC-CORE-005 | core/01/02_CONCURRENCY_GRAPH.md                  | Spec     | Complete |                                       |
| DOC-CORE-006 | core/02/01_CORE_TYPES_SPEC.md                    | Spec     | Complete |                                       |
| DOC-CORE-007 | core/02/02_ADVANCED_TYPES.md                     | Spec     | Complete |                                       |
| DOC-CORE-008 | core/03/01_CORE_TYPES_IMPLEMENTATION.md          | Spec     | Complete |                                       |
| DOC-CORE-009 | core/03/02_DI_SYSTEM.md                          | Spec     | Complete |                                       |
| DOC-CORE-010 | core/03/03_UTILITIES.md                          | Spec     | Complete |                                       |
| DOC-CORE-011 | core/03/04_HOOKS_PLUGINS.md                      | Spec     | Complete |                                       |
| DOC-CORE-012 | core/03/05_TESTING.md                            | Spec     | Complete |                                       |
| DOC-CORE-013 | core/04/01_COMPILATION_CACHE.md                  | Spec     | Complete |                                       |
| DOC-CORE-014 | core/04/02_LIFECYCLE_DIAGNOSTICS.md              | Spec     | Complete |                                       |
| DOC-CORE-015 | core/05/01_IMPLEMENTATION_GUIDE.md               | Index    | Active   | Phase roadmap index (refactored v7.0) |
| DOC-CORE-016 | core/06/01_OPTIMIZATION_STRATEGY.md              | Spec     | Complete |                                       |
| DOC-CORE-017 | core/06/02_POLICY_ENGINE.md                      | Spec     | Complete |                                       |
| DOC-CORE-018 | core/README.md                                   | Index    | Complete |                                       |
| DOC-CORE-019 | core/05/02_PHASE1_MVP.md                         | Spec     | Complete | Phase 1: MVP (10 days)                |
| DOC-CORE-020 | core/05/03_PHASE2_CORE_FEATURES.md               | Spec     | Complete | Phase 2: Core Features (15 days)      |
| DOC-CORE-021 | core/05/04_PHASE3_ADVANCED.md                    | Spec     | Complete | Phase 3: Advanced (8 days)            |
| DOC-CORE-022 | core/05/05_PHASE4_PRODUCTION.md                  | Spec     | Complete | Phase 4: Production (5 days)          |
| DOC-CORE-023 | core/00/03_EXAMPLES_FAQ_APPENDIX.md              | Appendix | Active   | Examples FAQ appendix                 |
| DOC-CORE-024 | core/03/06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md | Appendix | Active   | Core types implementation appendix    |

### 4.3 ADR

| Doc ID      | Path                                            | Role     | Status     | Notes                                |
| ----------- | ----------------------------------------------- | -------- | ---------- | ------------------------------------ |
| DOC-ADR-001 | adr/ADR-001-IMMUTABILITY.md                     | ADR      | Accepted   |                                      |
| DOC-ADR-002 | adr/ADR-002-EFFECT_FIVE_LAYER.md                | ADR      | Accepted   |                                      |
| DOC-ADR-003 | adr/ADR-003-EFFECT_STANDARDIZATION.md           | ADR      | Accepted   |                                      |
| DOC-ADR-004 | adr/ADR-004-DI_RUN_RETURN.md                    | ADR      | Accepted   |                                      |
| DOC-ADR-005 | adr/ADR-005-SCOPE_ABSTRACTION.md                | ADR      | Accepted   |                                      |
| DOC-ADR-006 | adr/ADR-006-CONSTRUCTOR_INJECTION.md            | ADR      | Accepted   |                                      |
| DOC-ADR-007 | adr/ADR-007-EXCEPTIONS_IMPLEMENTATION.md        | ADR      | Accepted   |                                      |
| DOC-ADR-008 | adr/ADR-008-BACKPORTS_INTEGRATION.md            | ADR      | Accepted   |                                      |
| DOC-ADR-009 | adr/ADR-009-TYPE_VARIABLE_MANAGEMENT.md         | ADR      | Accepted   |                                      |
| DOC-ADR-010 | adr/ADR-010-ASYNC_PROCESSING.md                 | ADR      | Accepted   |                                      |
| DOC-ADR-011 | adr/ADR-011-OBSERVABILITY_STRATEGY.md           | ADR      | Accepted   |                                      |
| DOC-ADR-012 | adr/ADR-012-THREAD_SAFETY.md                    | ADR      | Accepted   |                                      |
| DOC-ADR-013 | adr/ADR-013-PROGRESSIVE_COMPILATION.md          | ADR      | Accepted   |                                      |
| DOC-ADR-014 | adr/ADR-014-PARALLEL_RESOLUTION.md              | ADR      | Accepted   |                                      |
| DOC-ADR-015 | adr/ADR-015-OPENTELEMETRY.md                    | ADR      | Accepted   |                                      |
| DOC-ADR-016 | adr/ADR-016-GLOBAL_CACHE.md                     | ADR      | Accepted   |                                      |
| DOC-ADR-017 | adr/ADR-017-HKT_SIMULATION.md                   | ADR      | Accepted   |                                      |
| DOC-ADR-018 | adr/ADR-018-GRAPH_PERSISTENCE.md                | ADR      | Accepted   |                                      |
| DOC-ADR-019 | adr/ADR-019-VISUALIZATION.md                    | ADR      | Superseded |                                      |
| DOC-ADR-020 | adr/ADR-020-ENTERPRISE_ARCHITECTURE.md          | ADR      | Accepted   |                                      |
| DOC-ADR-021 | adr/ADR-021-CONFIG_DSL_SYNTAX_SUGAR.md          | ADR      | Accepted   |                                      |
| DOC-ADR-022 | adr/ADR-022-OPERATOR_OVERLOADING.md             | ADR      | Accepted   |                                      |
| DOC-ADR-023 | adr/ADR-023-RESULT_TYPE_DEFINITION.md           | ADR      | Accepted   |                                      |
| DOC-ADR-024 | adr/ADR-024-RESULT_EXTENSIONS.md                | ADR      | Accepted   |                                      |
| DOC-ADR-025 | adr/ADR-025-OPTIONAL-DEPENDENCIES.md            | ADR      | Accepted   |                                      |
| DOC-ADR-026 | adr/ADR-026-SERIALIZATION_STRATEGY.md           | ADR      | Accepted   |                                      |
| DOC-ADR-027 | adr/ADR-027-HOOK_CONTRACTS.md                   | ADR      | Accepted   |                                      |
| DOC-ADR-028 | adr/ADR-028-ERROR_CHANNEL_POLICY.md             | ADR      | Accepted   |                                      |
| DOC-ADR-029 | adr/ADR-029-MAPBACKEND_STRATEGY.md              | ADR      | Accepted   |                                      |
| DOC-ADR-030 | adr/ADR-030-DEPENDENCY_KEY_POLICY.md            | ADR      | Accepted   |                                      |
| DOC-ADR-031 | adr/ADR-031-FIELD_CAPABILITY_ABSORPTION.md      | ADR      | Accepted   |                                      |
| DOC-ADR-032 | adr/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md      | ADR      | Accepted   |                                      |
| DOC-ADR-033 | adr/ADR-033-DEPENDENCY_CYCLE_POLICY.md          | ADR      | Accepted   |                                      |
| DOC-ADR-034 | adr/ADR-034-PIPELINE_DSL_SPECIFICATION.md       | ADR      | Accepted   |                                      |
| DOC-ADR-035 | adr/ADR-035-ORCHESTRATION_ADAPTER_CONTRACT.md   | ADR      | Accepted   |                                      |
| DOC-ADR-036 | adr/ADR-036-RESOURCE_LIMITS_PLACEMENT.md        | ADR      | Accepted   |                                      |
| DOC-ADR-037 | adr/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md | ADR      | Accepted   |                                      |
| DOC-ADR-038 | adr/ADR_AUDIT_REPORT.md                         | ADR      | Active     |                                      |
| DOC-ADR-039 | adr/ADR_DEPENDENCY_MAP.md                       | ADR      | Active     |                                      |
| DOC-ADR-040 | adr/ADR_INDEX.md                                | ADR      | Active     |                                      |
| DOC-ADR-041 | adr/templates/ADR_TEMPLATE.md                   | Template | Draft      |                                      |
| DOC-ADR-042 | adr/README.md                                   | Index    | Active     |                                      |
| DOC-ADR-043 | adr/ADR_CODE_LINKS.md                           | Registry | Active     | ADR/code bidirectional link registry |

### 4.4 Guides

| Doc ID        | Path                                                 | Role   | Status | Notes                                         |
| ------------- | ---------------------------------------------------- | ------ | ------ | --------------------------------------------- |
| DOC-GUIDE-001 | guides/fp/01_MONAD_DECISION.md                       | Guide  | Active |                                               |
| DOC-GUIDE-002 | guides/perf/01_BENCHMARKS.md                         | Guide  | Active |                                               |
| DOC-GUIDE-003 | guides/usage/01_CODE_EXAMPLES.md                     | Index  | Active | Example registry (refactored, 44 Example IDs) |
| DOC-GUIDE-004 | guides/design/01_DESIGN_STYLE_GUIDE.md               | Guide  | Active |                                               |
| DOC-GUIDE-005 | guides/reference/02_DEVELOPER_CHEATSHEET.md          | Guide  | Active |                                               |
| DOC-GUIDE-006 | guides/usage/03_ENTERPRISE_POSITIONING.md            | Guide  | Active |                                               |
| DOC-GUIDE-007 | guides/reference/03_GLOSSARY.md                      | Guide  | Active |                                               |
| DOC-GUIDE-008 | guides/design/02_GUIDE_ORGANIZATION.md               | Guide  | Active |                                               |
| DOC-GUIDE-009 | guides/usage/02_MIGRATION_GUIDE.md                   | Guide  | Active |                                               |
| DOC-GUIDE-010 | guides/reference/01_QUICK_REFERENCE.md               | Guide  | Active |                                               |
| DOC-GUIDE-011 | guides/README.md                                     | Index  | Active |                                               |
| DOC-GUIDE-012 | guides/reference/README.md                           | Index  | Active |                                               |
| DOC-GUIDE-013 | guides/design/README.md                              | Index  | Active |                                               |
| DOC-GUIDE-014 | guides/usage/README.md                               | Index  | Active |                                               |
| DOC-GUIDE-015 | guides/fp/README.md                                  | Index  | Active |                                               |
| DOC-GUIDE-016 | guides/perf/README.md                                | Index  | Active |                                               |
| DOC-GUIDE-017 | guides/reference/04_TESTING_STRATEGY.md              | Guide  | Active |                                               |
| DOC-GUIDE-035 | guides/reference/08_CODE_QUALITY_REPORT.md           | Report | Active | Code quality & coverage analysis              |
| DOC-GUIDE-018 | guides/reference/05_RUNBOOK_REGISTRY.md              | Guide  | Active |                                               |
| DOC-GUIDE-039 | guides/reference/runbooks/README.md                  | Index  | Active | Runbook index                                 |
| DOC-GUIDE-040 | guides/reference/runbooks/01_ENVIRONMENT_SETUP.md    | Guide  | Active | Environment setup runbooks                    |
| DOC-GUIDE-041 | guides/reference/runbooks/02_POLICY_GATES.md         | Guide  | Active | Policy + SSOT gates                           |
| DOC-GUIDE-042 | guides/reference/runbooks/03_TESTS_AND_DOCS.md       | Guide  | Active | Tests, docs, and quality gates                |
| DOC-GUIDE-043 | guides/reference/runbooks/04_ANALYSIS_AND_ARCH.md    | Guide  | Active | Architecture + analysis runbooks              |
| DOC-GUIDE-044 | guides/reference/runbooks/05_SCENARIOS_AND_IR.md     | Guide  | Active | Scenarios + IR runbooks                       |
| DOC-GUIDE-045 | guides/reference/runbooks/06_OPS_AND_DIAGNOSTICS.md  | Guide  | Active | Ops, diagnostics, integration                 |
| DOC-GUIDE-046 | guides/reference/runbooks/07_BENCHMARKS.md           | Guide  | Active | Benchmark runbooks                            |
| DOC-GUIDE-047 | guides/reference/runbooks/08_MAINTENANCE_AND_SYNC.md | Guide  | Active | Maintenance + sync runbooks                   |
| DOC-GUIDE-048 | guides/reference/runbooks/09_MAKEFILE_AND_CI.md      | Guide  | Active | Makefile + CI runbooks                        |
| DOC-GUIDE-019 | guides/reference/06_REPO_LAYOUT.md                   | Guide  | Active |                                               |
| DOC-GUIDE-020 | guides/reference/07_PACKAGE_METADATA_POLICY.md       | Guide  | Active |                                               |
| DOC-GUIDE-021 | guides/reference/08_CLI_CONFIG_PRECEDENCE.md         | Guide  | Active |                                               |
| DOC-GUIDE-022 | guides/reference/09_AUTONOMOUS_EXECUTION.md          | Guide  | Active |                                               |
| DOC-GUIDE-023 | guides/reference/10_IDE_TOOLING.md                   | Guide  | Active |                                               |
| DOC-GUIDE-036 | guides/reference/11_DOCUMENTATION_STYLE_GUIDE.md     | Guide  | Active | Documentation style guide                     |
| DOC-GUIDE-037 | guides/reference/12_SPEC_WORKFLOW.md                 | Guide  | Active | SpecKit workflow                              |
| DOC-GUIDE-038 | guides/reference/13_FORMAT_SELECTION_GUIDE.md        | Guide  | Active | Format selection guide                        |
| DOC-GUIDE-024 | guides/perf/02_RESOURCE_LIMITS_TUNING.md             | Guide  | Active |                                               |
| DOC-GUIDE-025 | guides/perf/03_METRICS_AGGREGATION.md                | Guide  | Active |                                               |
| DOC-GUIDE-026 | guides/perf/04_CI_INTEGRATION.md                     | Guide  | Active |                                               |
| DOC-GUIDE-027 | guides/perf/05_MONITORING_INTEGRATION.md             | Guide  | Active |                                               |
| DOC-GUIDE-028 | guides/perf/06_TROUBLESHOOTING.md                    | Guide  | Active |                                               |
| DOC-GUIDE-039 | guides/perf/07_DASHBOARD_TEMPLATES.md                | Guide  | Active |                                               |
| DOC-GUIDE-029 | guides/usage/04_BASIC_USAGE.md                       | Guide  | Active |                                               |
| DOC-GUIDE-030 | guides/usage/05_ADVANCED_FEATURES.md                 | Guide  | Active |                                               |
| DOC-GUIDE-031 | guides/usage/06_OPTIMIZATION_ERROR.md                | Guide  | Active |                                               |
| DOC-GUIDE-032 | guides/usage/07_CONVENTIONS_TYPES.md                 | Guide  | Active |                                               |
| DOC-GUIDE-033 | guides/usage/08_APPLICATION_PATTERNS.md              | Guide  | Active |                                               |

### 4.5 Data Platform

| Doc ID       | Path                                                                  | Role     | Status | Notes                         |
| ------------ | --------------------------------------------------------------------- | -------- | ------ | ----------------------------- |
| DOC-DATA-001 | guides/data-platform/00_INTRO/01_FAST_READ.md                         | Guide    | Active |                               |
| DOC-DATA-002 | guides/data-platform/00_INTRO/02_OVERVIEW.md                          | Guide    | Active |                               |
| DOC-DATA-003 | guides/data-platform/01_DSL.md                                        | Guide    | Active |                               |
| DOC-DATA-004 | guides/data-platform/02_METADATA_POLICY.md                            | Guide    | Active |                               |
| DOC-DATA-005 | guides/data-platform/03_ADAPTERS.md                                   | Guide    | Active |                               |
| DOC-DATA-006 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE.md          | Guide    | Active |                               |
| DOC-DATA-007 | guides/data-platform/04_CONNECTORS/02_SCHEMA_CHECKPOINT.md            | Guide    | Active |                               |
| DOC-DATA-008 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB.md                | Guide    | Active |                               |
| DOC-DATA-009 | guides/data-platform/04_CONNECTORS/04_SOURCE_RESILIENCE_CHEATSHEET.md | Guide    | Active |                               |
| DOC-DATA-010 | guides/data-platform/04_CONNECTORS/05_FUSION_ACCEPTANCE_CASES.md      | Guide    | Active |                               |
| DOC-DATA-011 | guides/data-platform/04_CONNECTORS/06_MULTI_SINK_POC.md               | Guide    | Active |                               |
| DOC-DATA-012 | guides/data-platform/04_CONNECTORS/07_DB_OBJECT_STORE_POC.md          | Guide    | Active |                               |
| DOC-DATA-013 | guides/data-platform/04_CONNECTORS/09_RDBMS_DOLPHINDB_POC.md          | Guide    | Active |                               |
| DOC-DATA-014 | guides/data-platform/04_CONNECTORS/10_MULTI_SOURCE_FUSION_POC.md      | Guide    | Active |                               |
| DOC-DATA-015 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E.md              | Guide    | Active |                               |
| DOC-DATA-016 | guides/data-platform/04_CONNECTORS/12_MEMMAP_POC.md                   | Guide    | Active |                               |
| DOC-DATA-017 | guides/data-platform/04_CONNECTORS/README.md                          | Index    | Active |                               |
| DOC-DATA-018 | guides/data-platform/05_PIT_CDC/01_FOUNDATIONS.md                     | Guide    | Active |                               |
| DOC-DATA-019 | guides/data-platform/05_PIT_CDC/02_OPERATIONS_RECOVERY.md             | Guide    | Active |                               |
| DOC-DATA-020 | guides/data-platform/05_PIT_CDC/03_CDC_MERGE_CHECKPOINT.md            | Guide    | Active |                               |
| DOC-DATA-021 | guides/data-platform/05_PIT_CDC/04_PIT_QUERY_FAILURES.md              | Guide    | Active |                               |
| DOC-DATA-022 | guides/data-platform/05_PIT_CDC/05_RDBMS_CDC_PIT_POC.md               | Guide    | Active |                               |
| DOC-DATA-023 | guides/data-platform/05_PIT_CDC/06_MULTI_SOURCE_PIT_POC.md            | Guide    | Active |                               |
| DOC-DATA-024 | guides/data-platform/05_PIT_CDC/07_BINLOG_CDC_PIT_POC.md              | Guide    | Active |                               |
| DOC-DATA-025 | guides/data-platform/05_PIT_CDC/README.md                             | Index    | Active |                               |
| DOC-DATA-026 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md                   | Guide    | Active |                               |
| DOC-DATA-027 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE.md            | Guide    | Active |                               |
| DOC-DATA-028 | guides/data-platform/07_OPERATIONS/02_PERFORMANCE_BACKFILL.md         | Guide    | Active |                               |
| DOC-DATA-029 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md        | Guide    | Active |                               |
| DOC-DATA-030 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION.md      | Guide    | Active |                               |
| DOC-DATA-031 | guides/data-platform/07_OPERATIONS/05_OPERATIONAL_CHECKLIST.md        | Guide    | Active |                               |
| DOC-DATA-032 | guides/data-platform/07_OPERATIONS/06_INCIDENT_TEMPLATE.md            | Guide    | Active |                               |
| DOC-DATA-033 | guides/data-platform/07_OPERATIONS/README.md                          | Index    | Active |                               |
| DOC-DATA-034 | guides/data-platform/08_BI_CONSUMPTION.md                             | Guide    | Active |                               |
| DOC-DATA-035 | guides/data-platform/09_STREAMING_REALTIME.md                         | Guide    | Active |                               |
| DOC-DATA-036 | guides/data-platform/10_FEATURE_STORE_ML.md                           | Guide    | Active |                               |
| DOC-DATA-037 | guides/data-platform/11_DATA_APIS_SHARING.md                          | Guide    | Active |                               |
| DOC-DATA-038 | guides/data-platform/12_INTEGRATION_RECOMMENDATIONS.md                | Guide    | Active |                               |
| DOC-DATA-039 | guides/data-platform/90_APPENDIX.md                                   | Guide    | Active |                               |
| DOC-DATA-040 | guides/data-platform/README.md                                        | Index    | Active |                               |
| DOC-DATA-041 | guides/data-platform/13_SPEC_PLAN_RUNNER.md                           | Guide    | Active |                               |
| DOC-DATA-042 | guides/data-platform/04_CONNECTORS/08_REDIS_SNAPSHOT_POC.md           | Guide    | Active |                               |
| DOC-DATA-043 | guides/data-platform/04_CONNECTORS/13_A_SHARE_MIDLOW_FREQ_POC.md      | Guide    | Active |                               |
| DOC-DATA-044 | guides/data-platform/05_PIT_CDC/08_FUNDAMENTAL_PIT_A_SHARE.md         | Guide    | Active |                               |
| DOC-DATA-045 | guides/data-platform/14_DOMAIN_MODELING.md                            | Guide    | Active |                               |
| DOC-DATA-046 | guides/data-platform/04_CONNECTORS/14_CSV_OPTIONS.md                  | Guide    | Active |                               |
| DOC-DATA-047 | guides/data-platform/15_REFERENCE_SERVICES.md                         | Guide    | Active |                               |
| DOC-DATA-048 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT.md                   | Guide    | Active |                               |
| DOC-DATA-049 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md         | Guide    | Active |                               |
| DOC-DATA-050 | guides/data-platform/05_PIT_CDC/09_CDC_MERGE_CHECKPOINT_APPENDIX.md   | Appendix | Active | CDC merge/checkpoint appendix |
| DOC-DATA-051 | guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md                  | Guide    | Active | IR execution architecture     |

### 4.6 Planning

| Doc ID       | Path                                       | Role     | Status | Notes                   |
| ------------ | ------------------------------------------ | -------- | ------ | ----------------------- |
| DOC-PLAN-001 | planning/00/01_ECOSYSTEM_PLAN.md           | Plan     | Active |                         |
| DOC-PLAN-002 | planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md | Plan     | Active |                         |
| DOC-PLAN-003 | planning/00/03_CLOSED_LOOP_CHECKLIST.md    | Plan     | Active |                         |
| DOC-PLAN-004 | planning/00/04_FULL_PICTURE_PROGRESS.md    | Plan     | Active |                         |
| DOC-PLAN-005 | planning/README.md                         | Index    | Active |                         |
| DOC-PLAN-006 | planning/00/05_ECOSYSTEM_PLAN_APPENDIX.md  | Appendix | Active | Ecosystem plan appendix |
| DOC-PLAN-007 | planning/01/01_IR_EXECUTION_PLAN.md        | Plan     | Active | IR execution plan       |

---

## 5. Version History

| Version | Date       | Notes                                                                                                                 |
| ------- | ---------- | --------------------------------------------------------------------------------------------------------------------- |
| 3.9     | 2026-02-28 | Register ADR code link registry and dashboard templates guide.                                                        |
| 3.8     | 2026-02-27 | Register IR execution architecture guide.                                                                             |
| 3.7     | 2026-02-26 | Align ADR-037 status with ADR metadata and ADR index.                                                                 |
| 3.6     | 2026-02-26 | Reassign ADR Doc IDs to align ADR-036/ADR-037 numbering.                                                              |
| 3.5     | 2026-02-26 | Register ADR-037 and IR execution plan.                                                                               |
| 3.4     | 2026-02-25 | Register format selection guide.                                                                                      |
| 3.3     | 2026-02-23 | Register SpecKit workflow guide.                                                                                      |
| 3.2     | 2026-02-21 | Register appendices (roadmap, ecosystem plan, examples FAQ, core types, CDC merge) and documentation style guide.     |
| 3.1     | 2026-02-20 | **MAJOR**: Remove intermediate process docs from registry after cleanup (retire DOC-ROOT-006..015, DOC-GUIDE-034).    |
| 3.0     | 2026-02-20 | **MAJOR**: Archive intermediate phase reports under .archive and retain audit/progress summaries (DOC-ROOT-006..015). |
| 2.0     | 2026-02-20 | **MAJOR**: Consolidate documentation quality tooling and style guide registration.                                    |
| 1.4     | 2026-02-20 | Register next steps roadmap (DOC-ROOT-012) - Planning future enhancements                                             |
| 1.3     | 2026-02-20 | Register format analysis report (DOC-ROOT-011) and new format checker tool                                            |
| 1.2     | 2026-02-20 | Register comprehensive documentation review (DOC-ROOT-010) - Full project audit                                       |
| 1.1     | 2026-02-20 | Register Phase 7 comprehensive summary (DOC-ROOT-009) - FINAL SIGN-OFF                                                |
| 1.0     | 2026-02-20 | Register Phase 6 final summary (DOC-ROOT-008) - PRODUCTION READY                                                      |
| 0.9     | 2026-02-20 | Register Phase 5 optimization summary (DOC-ROOT-007)                                                                  |
| 0.8     | 2026-02-20 | Register audit report, implementation phases, and usage modules                                                       |
| 0.7     | 2026-02-20 | Update MapBackend ADR and perf metrics docs for new fields                                                            |
| 0.6     | 2026-02-19 | Update core specs for resource limits and metrics; clarify ADR-036 rationale                                          |
| 0.5     | 2026-02-19 | Add perf guide entries for resource limits and metrics aggregation                                                    |
| 0.4     | 2026-02-19 | Register ADR-036 and refresh registry timestamp                                                                       |
| 0.3     | 2026-02-14 | Update tooling/metadata docs and refresh registry timestamp                                                           |
| 0.2     | 2026-02-08 | Align registry statuses with document metadata                                                                        |
| 0.1     | 2026-02-03 | Initial registry baseline                                                                                             |
