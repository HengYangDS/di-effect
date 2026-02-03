# DOC_REGISTRY - Document Registry (SSOT)

**Last Updated**: 2026-02-03<br>
**Status**: Active (SSOT registry)<br>
**Owner**: Architecture Committee<br>

## 1. Purpose

> **Section Goal**: Provide a single registry for all SSOT docs and prevent drift.

The registry assigns stable Doc IDs and is the only authoritative index.
All indexes reference this registry. New documents must be registered here
before they are linked elsewhere.

## 2. Doc ID Scheme

> **Section Goal**: Define stable identifiers that do not change on rename.

| Code | Domain | Example | Notes |
| --- | --- | --- | --- |
| ROOT | Root docs | `DOC-ROOT-001` | repo-level entries |
| CORE | Core design | `DOC-CORE-001` | runtime + core design |
| ADR | Decisions | `DOC-ADR-001` | ADRs keep their ADR numbers |
| GUIDE | Guides | `DOC-GUIDE-001` | usage + best practices |
| DATA | Data platform | `DOC-DATA-001` | guides/data-platform |
| PLAN | Planning | `DOC-PLAN-001` | roadmap + execution |

Rules:
- Doc IDs are stable; never reuse or renumber them.
- File names may change, but Doc IDs remain fixed.
- Add new entries by appending to the relevant domain section.

## 3. Governance

> **Section Goal**: Enforce SSOT, MECE, and deterministic updates.

- Every document under `docs/ssot` must appear in this registry.
- Index files must link through Doc IDs (no ad-hoc lists).
- Status values: `Active`, `Draft`, `Superseded`.
- `Index` and `Template` roles are navigational, not canonical.

## 4. Registry


### 4.1 Root

| Doc ID | Path | Role | Status | Notes |
| --- | --- | --- | --- | --- |
| DOC-ROOT-001 | DOC_REGISTRY.md | Registry | Active |  |
| DOC-ROOT-002 | NOTICE.md | Notice | Active |  |
| DOC-ROOT-003 | README.md | Index | Active |  |

### 4.2 Core

| Doc ID | Path | Role | Status | Notes |
| --- | --- | --- | --- | --- |
| DOC-CORE-001 | core/00_01_QUICK_START.md | Spec | Active |  |
| DOC-CORE-002 | core/00_02_EXAMPLES_FAQ.md | Spec | Active |  |
| DOC-CORE-003 | core/00_PROJECT_STATUS.md | Spec | Active |  |
| DOC-CORE-004 | core/01_01_LAYERS_DSL.md | Spec | Active |  |
| DOC-CORE-005 | core/01_02_CONCURRENCY_GRAPH.md | Spec | Active |  |
| DOC-CORE-006 | core/02_01_CORE_TYPES_SPEC.md | Spec | Active |  |
| DOC-CORE-007 | core/02_02_ADVANCED_TYPES.md | Spec | Active |  |
| DOC-CORE-008 | core/03_01_CORE_TYPES_IMPLEMENTATION.md | Spec | Active |  |
| DOC-CORE-009 | core/03_02_DI_SYSTEM.md | Spec | Active |  |
| DOC-CORE-010 | core/03_03_UTILITIES.md | Spec | Active |  |
| DOC-CORE-011 | core/03_04_HOOKS_PLUGINS.md | Spec | Active |  |
| DOC-CORE-012 | core/03_05_TESTING.md | Spec | Active |  |
| DOC-CORE-013 | core/04_01_COMPILATION_CACHE.md | Spec | Active |  |
| DOC-CORE-014 | core/04_02_LIFECYCLE_DIAGNOSTICS.md | Spec | Active |  |
| DOC-CORE-015 | core/05_IMPLEMENTATION_GUIDE.md | Spec | Active |  |
| DOC-CORE-016 | core/06_01_OPTIMIZATION_STRATEGY.md | Spec | Active |  |
| DOC-CORE-017 | core/06_02_POLICY_ENGINE.md | Spec | Active |  |
| DOC-CORE-018 | core/README.md | Index | Active |  |

### 4.3 ADR

| Doc ID | Path | Role | Status | Notes |
| --- | --- | --- | --- | --- |
| DOC-ADR-001 | adr/ADR-001-IMMUTABILITY.md | ADR | Active |  |
| DOC-ADR-002 | adr/ADR-002-EFFECT_FIVE_LAYER.md | ADR | Active |  |
| DOC-ADR-003 | adr/ADR-003-EFFECT_STANDARDIZATION.md | ADR | Active |  |
| DOC-ADR-004 | adr/ADR-004-DI_RUN_RETURN.md | ADR | Active |  |
| DOC-ADR-005 | adr/ADR-005-SCOPE_ABSTRACTION.md | ADR | Active |  |
| DOC-ADR-006 | adr/ADR-006-CONSTRUCTOR_INJECTION.md | ADR | Active |  |
| DOC-ADR-007 | adr/ADR-007-EXCEPTIONS_IMPLEMENTATION.md | ADR | Active |  |
| DOC-ADR-008 | adr/ADR-008-BACKPORTS_INTEGRATION.md | ADR | Active |  |
| DOC-ADR-009 | adr/ADR-009-TYPE_VARIABLE_MANAGEMENT.md | ADR | Active |  |
| DOC-ADR-010 | adr/ADR-010-ASYNC_PROCESSING.md | ADR | Active |  |
| DOC-ADR-011 | adr/ADR-011-OBSERVABILITY_STRATEGY.md | ADR | Active |  |
| DOC-ADR-012 | adr/ADR-012-THREAD_SAFETY.md | ADR | Active |  |
| DOC-ADR-013 | adr/ADR-013-PROGRESSIVE_COMPILATION.md | ADR | Active |  |
| DOC-ADR-014 | adr/ADR-014-PARALLEL_RESOLUTION.md | ADR | Active |  |
| DOC-ADR-015 | adr/ADR-015-OPENTELEMETRY.md | ADR | Active |  |
| DOC-ADR-016 | adr/ADR-016-GLOBAL_CACHE.md | ADR | Active |  |
| DOC-ADR-017 | adr/ADR-017-HKT_SIMULATION.md | ADR | Active |  |
| DOC-ADR-018 | adr/ADR-018-GRAPH_PERSISTENCE.md | ADR | Active |  |
| DOC-ADR-019 | adr/ADR-019-VISUALIZATION.md | ADR | Active |  |
| DOC-ADR-020 | adr/ADR-020-ENTERPRISE_ARCHITECTURE.md | ADR | Active |  |
| DOC-ADR-021 | adr/ADR-021-CONFIG_DSL_SYNTAX_SUGAR.md | ADR | Active |  |
| DOC-ADR-022 | adr/ADR-022-OPERATOR_OVERLOADING.md | ADR | Active |  |
| DOC-ADR-023 | adr/ADR-023-RESULT_TYPE_DEFINITION.md | ADR | Active |  |
| DOC-ADR-024 | adr/ADR-024-RESULT_EXTENSIONS.md | ADR | Active |  |
| DOC-ADR-025 | adr/ADR-025-OPTIONAL-DEPENDENCIES.md | ADR | Active |  |
| DOC-ADR-026 | adr/ADR-026-SERIALIZATION_STRATEGY.md | ADR | Active |  |
| DOC-ADR-027 | adr/ADR-027-HOOK_CONTRACTS.md | ADR | Active |  |
| DOC-ADR-028 | adr/ADR-028-ERROR_CHANNEL_POLICY.md | ADR | Active |  |
| DOC-ADR-029 | adr/ADR-029-MAPBACKEND_STRATEGY.md | ADR | Active |  |
| DOC-ADR-030 | adr/ADR-030-DEPENDENCY_KEY_POLICY.md | ADR | Active |  |
| DOC-ADR-031 | adr/ADR-031-FIELD_CAPABILITY_ABSORPTION.md | ADR | Active |  |
| DOC-ADR-032 | adr/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md | ADR | Active |  |
| DOC-ADR-033 | adr/ADR-033-DEPENDENCY_CYCLE_POLICY.md | ADR | Active |  |
| DOC-ADR-034 | adr/ADR-034-PIPELINE_DSL_SPECIFICATION.md | ADR | Active |  |
| DOC-ADR-035 | adr/ADR-035-ORCHESTRATION_ADAPTER_CONTRACT.md | ADR | Active |  |
| DOC-ADR-036 | adr/ADR_AUDIT_REPORT.md | ADR | Active |  |
| DOC-ADR-037 | adr/ADR_DEPENDENCY_MAP.md | ADR | Active |  |
| DOC-ADR-038 | adr/ADR_INDEX.md | ADR | Active |  |
| DOC-ADR-039 | adr/ADR_TEMPLATE.md | Template | Active |  |
| DOC-ADR-040 | adr/README.md | Index | Active |  |

### 4.4 Guides

| Doc ID | Path | Role | Status | Notes |
| --- | --- | --- | --- | --- |
| DOC-GUIDE-001 | guides/01_01_MONAD_DECISION.md | Guide | Active |  |
| DOC-GUIDE-002 | guides/BENCHMARK_SPEC.md | Guide | Active |  |
| DOC-GUIDE-003 | guides/CODE_EXAMPLES.md | Guide | Active |  |
| DOC-GUIDE-004 | guides/DESIGN_STYLE_GUIDE.md | Guide | Active |  |
| DOC-GUIDE-005 | guides/DEVELOPER_CHEATSHEET.md | Guide | Active |  |
| DOC-GUIDE-006 | guides/ENTERPRISE_POSITIONING_AND_EXTENSIBILITY.md | Guide | Active |  |
| DOC-GUIDE-007 | guides/GLOSSARY.md | Guide | Active |  |
| DOC-GUIDE-008 | guides/GUIDE_ORGANIZATION.md | Guide | Active |  |
| DOC-GUIDE-009 | guides/MIGRATION_GUIDE.md | Guide | Active |  |
| DOC-GUIDE-010 | guides/QUICK_REFERENCE.md | Guide | Active |  |
| DOC-GUIDE-011 | guides/README.md | Index | Active |  |

### 4.5 Data Platform

| Doc ID | Path | Role | Status | Notes |
| --- | --- | --- | --- | --- |
| DOC-DATA-001 | guides/data-platform/00_01_FAST_READ.md | Guide | Active |  |
| DOC-DATA-002 | guides/data-platform/00_02_OVERVIEW.md | Guide | Active |  |
| DOC-DATA-003 | guides/data-platform/01_01_DSL.md | Guide | Active |  |
| DOC-DATA-004 | guides/data-platform/02_01_METADATA_POLICY.md | Guide | Active |  |
| DOC-DATA-005 | guides/data-platform/03_01_ADAPTERS.md | Guide | Active |  |
| DOC-DATA-006 | guides/data-platform/04_CONNECTORS/04_01_DISTRIBUTED_COMPUTE.md | Guide | Active |  |
| DOC-DATA-007 | guides/data-platform/04_CONNECTORS/04_02_SCHEMA_CHECKPOINT.md | Guide | Active |  |
| DOC-DATA-008 | guides/data-platform/04_CONNECTORS/04_03_SQL_DOLPHINDB.md | Guide | Active |  |
| DOC-DATA-009 | guides/data-platform/04_CONNECTORS/04_04_SOURCE_RESILIENCE_CHEATSHEET.md | Guide | Active |  |
| DOC-DATA-010 | guides/data-platform/04_CONNECTORS/04_05_FUSION_ACCEPTANCE_CASES.md | Guide | Active |  |
| DOC-DATA-011 | guides/data-platform/04_CONNECTORS/04_06_MULTI_SINK_POC.md | Guide | Active |  |
| DOC-DATA-012 | guides/data-platform/04_CONNECTORS/04_07_DB_OBJECT_STORE_POC.md | Guide | Active |  |
| DOC-DATA-013 | guides/data-platform/04_CONNECTORS/04_09_RDBMS_DOLPHINDB_POC.md | Guide | Active |  |
| DOC-DATA-014 | guides/data-platform/04_CONNECTORS/04_10_MULTI_SOURCE_FUSION_POC.md | Guide | Active |  |
| DOC-DATA-015 | guides/data-platform/04_CONNECTORS/04_11_QUANT_DAILY_E2E.md | Guide | Active |  |
| DOC-DATA-016 | guides/data-platform/04_CONNECTORS/04_12_MEMMAP_POC.md | Guide | Active |  |
| DOC-DATA-017 | guides/data-platform/04_CONNECTORS/README.md | Index | Active |  |
| DOC-DATA-018 | guides/data-platform/05_PIT_CDC/05_01_FOUNDATIONS.md | Guide | Active |  |
| DOC-DATA-019 | guides/data-platform/05_PIT_CDC/05_02_OPERATIONS_RECOVERY.md | Guide | Active |  |
| DOC-DATA-020 | guides/data-platform/05_PIT_CDC/05_03_CDC_MERGE_CHECKPOINT.md | Guide | Active |  |
| DOC-DATA-021 | guides/data-platform/05_PIT_CDC/05_04_PIT_QUERY_FAILURES.md | Guide | Active |  |
| DOC-DATA-022 | guides/data-platform/05_PIT_CDC/05_05_RDBMS_CDC_PIT_POC.md | Guide | Active |  |
| DOC-DATA-023 | guides/data-platform/05_PIT_CDC/05_06_MULTI_SOURCE_PIT_POC.md | Guide | Active |  |
| DOC-DATA-024 | guides/data-platform/05_PIT_CDC/05_07_BINLOG_CDC_PIT_POC.md | Guide | Active |  |
| DOC-DATA-025 | guides/data-platform/05_PIT_CDC/README.md | Index | Active |  |
| DOC-DATA-026 | guides/data-platform/06_01_GOVERNANCE_OBSERVABILITY.md | Guide | Active |  |
| DOC-DATA-027 | guides/data-platform/07_OPERATIONS/07_01_PLATFORM_BASELINE.md | Guide | Active |  |
| DOC-DATA-028 | guides/data-platform/07_OPERATIONS/07_02_PERFORMANCE_BACKFILL.md | Guide | Active |  |
| DOC-DATA-029 | guides/data-platform/07_OPERATIONS/07_03_GOVERNANCE_COMPLIANCE.md | Guide | Active |  |
| DOC-DATA-030 | guides/data-platform/07_OPERATIONS/07_04_RELIABILITY_INTEGRATION.md | Guide | Active |  |
| DOC-DATA-031 | guides/data-platform/07_OPERATIONS/07_05_OPERATIONAL_CHECKLIST.md | Guide | Active |  |
| DOC-DATA-032 | guides/data-platform/07_OPERATIONS/07_06_INCIDENT_TEMPLATE.md | Guide | Active |  |
| DOC-DATA-033 | guides/data-platform/07_OPERATIONS/README.md | Index | Active |  |
| DOC-DATA-034 | guides/data-platform/08_01_BI_CONSUMPTION.md | Guide | Active |  |
| DOC-DATA-035 | guides/data-platform/09_01_STREAMING_REALTIME.md | Guide | Active |  |
| DOC-DATA-036 | guides/data-platform/10_01_FEATURE_STORE_ML.md | Guide | Active |  |
| DOC-DATA-037 | guides/data-platform/11_01_DATA_APIS_SHARING.md | Guide | Active |  |
| DOC-DATA-038 | guides/data-platform/12_01_INTEGRATION_RECOMMENDATIONS.md | Guide | Active |  |
| DOC-DATA-039 | guides/data-platform/90_01_APPENDIX.md | Guide | Active |  |
| DOC-DATA-040 | guides/data-platform/README.md | Index | Active |  |

### 4.6 Planning

| Doc ID | Path | Role | Status | Notes |
| --- | --- | --- | --- | --- |
| DOC-PLAN-001 | planning/00_01_ECOSYSTEM_PLAN.md | Plan | Active |  |
| DOC-PLAN-002 | planning/00_02_SSOT_ALIGNMENT_CHECKLIST.md | Plan | Active |  |
| DOC-PLAN-003 | planning/00_03_CLOSED_LOOP_CHECKLIST.md | Plan | Active |  |
| DOC-PLAN-004 | planning/00_04_FULL_PICTURE_PROGRESS.md | Plan | Active |  |
| DOC-PLAN-005 | planning/README.md | Index | Active |  |


## 5. Version History

| Version | Date | Notes |
| --- | --- | --- |
| 0.1 | 2026-02-03 | Initial registry baseline |
