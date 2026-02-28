SSOT Index
==========

.. toctree::
   :maxdepth: 1
   :caption: SSOT Root

   00_HOW_TO_READ
   00_STRUCTURE
   00_DEPLOYMENT_CHECKLIST
   00_NEXT_STEPS_ROADMAP
   README
   NOTICE
   REGISTRY

.. toctree::
   :maxdepth: 1
   :caption: ADRs

   adr/README
   adr/ADR_INDEX
   adr/ADR_DEPENDENCY_MAP
   adr/reports/ADR_AUDIT_REPORT
   adr/templates/ADR_TEMPLATE
   adr/current/ADR-001-IMMUTABILITY
   adr/current/ADR-002-EFFECT_FIVE_LAYER
   adr/current/ADR-003-EFFECT_STANDARDIZATION
   adr/current/ADR-004-DI_RUN_RETURN
   adr/current/ADR-005-SCOPE_ABSTRACTION
   adr/current/ADR-006-CONSTRUCTOR_INJECTION
   adr/current/ADR-007-EXCEPTIONS_IMPLEMENTATION
   adr/current/ADR-008-BACKPORTS_INTEGRATION
   adr/current/ADR-009-TYPE_VARIABLE_MANAGEMENT
   adr/current/ADR-010-ASYNC_PROCESSING
   adr/current/ADR-011-OBSERVABILITY_STRATEGY
   adr/current/ADR-012-THREAD_SAFETY
   adr/current/ADR-013-PROGRESSIVE_COMPILATION
   adr/current/ADR-014-PARALLEL_RESOLUTION
   adr/current/ADR-015-OPENTELEMETRY
   adr/current/ADR-016-GLOBAL_CACHE
   adr/current/ADR-017-HKT_SIMULATION
   adr/current/ADR-018-GRAPH_PERSISTENCE
   adr/current/ADR-020-ENTERPRISE_ARCHITECTURE
   adr/current/ADR-021-CONFIG_DSL_SYNTAX_SUGAR
   adr/current/ADR-022-OPERATOR_OVERLOADING
   adr/current/ADR-023-RESULT_TYPE_DEFINITION
   adr/current/ADR-024-RESULT_EXTENSIONS
   adr/current/ADR-025-OPTIONAL-DEPENDENCIES
   adr/current/ADR-026-SERIALIZATION_STRATEGY
   adr/current/ADR-027-HOOK_CONTRACTS
   adr/current/ADR-028-ERROR_CHANNEL_POLICY
   adr/current/ADR-029-MAPBACKEND_STRATEGY
   adr/current/ADR-030-DEPENDENCY_KEY_POLICY
   adr/current/ADR-031-FIELD_CAPABILITY_ABSORPTION
   adr/current/ADR-032-COMPATIBILITY_BASE_BOUNDARY
   adr/current/ADR-033-DEPENDENCY_CYCLE_POLICY
   adr/current/ADR-034-PIPELINE_DSL_SPECIFICATION
   adr/current/ADR-035-ORCHESTRATION_ADAPTER_CONTRACT
   adr/current/ADR-036-RESOURCE_LIMITS_PLACEMENT
   adr/current/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE

.. toctree::
   :maxdepth: 1
   :caption: ADR Archives

   adr/archives/ADR-019-VISUALIZATION

.. toctree::
   :maxdepth: 2
   :caption: Core

   core/README
   core/00/00_STATUS
   core/00/00_DOC_AUDIT
   core/00/01_QUICK_START
   core/00/02_EXAMPLES_FAQ
   core/01/01_LAYERS_DSL
   core/01/02_CONCURRENCY_GRAPH
   core/02/01_CORE_TYPES_SPEC
   core/02/02_ADVANCED_TYPES
   core/03/01_CORE_TYPES_IMPLEMENTATION
   core/03/02_DI_SYSTEM
   core/03/03_UTILITIES
   core/03/04_HOOKS_PLUGINS
   core/03/05_TESTING
   core/04/01_COMPILATION_CACHE
   core/04/02_LIFECYCLE_DIAGNOSTICS
   core/05/01_IMPLEMENTATION_GUIDE
   core/05/02_PHASE1_MVP
   core/05/03_PHASE2_CORE_FEATURES
   core/05/04_PHASE3_ADVANCED
   core/05/05_PHASE4_PRODUCTION
   core/06/01_OPTIMIZATION_STRATEGY
   core/06/02_POLICY_ENGINE

.. toctree::
   :maxdepth: 1
   :caption: Guides Overview

   guides/README

.. toctree::
   :maxdepth: 2
   :caption: Guides - Design

   guides/design/README
   guides/design/01_DESIGN_STYLE_GUIDE
   guides/design/02_GUIDE_ORGANIZATION

.. toctree::
   :maxdepth: 2
   :caption: Guides - FP

   guides/fp/README
   guides/fp/01_MONAD_DECISION

.. toctree::
   :maxdepth: 2
   :caption: Guides - Reference

   guides/reference/README
   guides/reference/01_QUICK_REFERENCE
   guides/reference/02_DEVELOPER_CHEATSHEET
   guides/reference/03_GLOSSARY
   guides/reference/04_TESTING_STRATEGY
   guides/reference/05_RUNBOOK_REGISTRY
   guides/reference/runbooks/README
   guides/reference/runbooks/01_ENVIRONMENT_SETUP
   guides/reference/runbooks/02_POLICY_GATES
   guides/reference/runbooks/03_TESTS_AND_DOCS
   guides/reference/runbooks/04_ANALYSIS_AND_ARCH
   guides/reference/runbooks/05_SCENARIOS_AND_IR
   guides/reference/runbooks/06_OPS_AND_DIAGNOSTICS
   guides/reference/runbooks/07_BENCHMARKS
   guides/reference/runbooks/08_MAINTENANCE_AND_SYNC
   guides/reference/runbooks/09_MAKEFILE_AND_CI
   guides/reference/06_REPO_LAYOUT
   guides/reference/07_PACKAGE_METADATA_POLICY
   guides/reference/08_CLI_CONFIG_PRECEDENCE
   guides/reference/09_AUTONOMOUS_EXECUTION
   guides/reference/10_IDE_TOOLING
   guides/reference/11_DOCUMENTATION_STYLE_GUIDE

.. toctree::
   :maxdepth: 2
   :caption: Guides - Usage

   guides/usage/README
   guides/usage/01_CODE_EXAMPLES
   guides/usage/04_BASIC_USAGE
   guides/usage/05_ADVANCED_FEATURES
   guides/usage/06_OPTIMIZATION_ERROR
   guides/usage/07_CONVENTIONS_TYPES
   guides/usage/08_APPLICATION_PATTERNS
   guides/usage/02_MIGRATION_GUIDE
   guides/usage/03_ENTERPRISE_POSITIONING

.. toctree::
   :maxdepth: 2
   :caption: Guides - Data Platform

   guides/data-platform/README
   guides/data-platform/00_INTRO/01_FAST_READ
   guides/data-platform/00_INTRO/02_OVERVIEW
   guides/data-platform/01_DSL
   guides/data-platform/02_METADATA_POLICY
   guides/data-platform/03_ADAPTERS
   guides/data-platform/04_CONNECTORS/README
   guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE
   guides/data-platform/04_CONNECTORS/02_SCHEMA_CHECKPOINT
   guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB
   guides/data-platform/04_CONNECTORS/04_SOURCE_RESILIENCE_CHEATSHEET
   guides/data-platform/04_CONNECTORS/05_FUSION_ACCEPTANCE_CASES
   guides/data-platform/04_CONNECTORS/06_MULTI_SINK_POC
   guides/data-platform/04_CONNECTORS/07_DB_OBJECT_STORE_POC
   guides/data-platform/04_CONNECTORS/08_REDIS_SNAPSHOT_POC
   guides/data-platform/04_CONNECTORS/09_RDBMS_DOLPHINDB_POC
   guides/data-platform/04_CONNECTORS/10_MULTI_SOURCE_FUSION_POC
   guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E
   guides/data-platform/04_CONNECTORS/12_MEMMAP_POC
   guides/data-platform/04_CONNECTORS/13_A_SHARE_MIDLOW_FREQ_POC
   guides/data-platform/04_CONNECTORS/14_CSV_OPTIONS
   guides/data-platform/05_PIT_CDC/README
   guides/data-platform/05_PIT_CDC/01_FOUNDATIONS
   guides/data-platform/05_PIT_CDC/02_OPERATIONS_RECOVERY
   guides/data-platform/05_PIT_CDC/03_CDC_MERGE_CHECKPOINT
   guides/data-platform/05_PIT_CDC/04_PIT_QUERY_FAILURES
   guides/data-platform/05_PIT_CDC/05_RDBMS_CDC_PIT_POC
   guides/data-platform/05_PIT_CDC/06_MULTI_SOURCE_PIT_POC
   guides/data-platform/05_PIT_CDC/07_BINLOG_CDC_PIT_POC
   guides/data-platform/05_PIT_CDC/08_FUNDAMENTAL_PIT_A_SHARE
   guides/data-platform/06_GOVERNANCE_OBSERVABILITY
   guides/data-platform/07_OPERATIONS/README
   guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE
   guides/data-platform/07_OPERATIONS/02_PERFORMANCE_BACKFILL
   guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE
   guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION
   guides/data-platform/07_OPERATIONS/05_OPERATIONAL_CHECKLIST
   guides/data-platform/07_OPERATIONS/06_INCIDENT_TEMPLATE
   guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK
   guides/data-platform/08_BI_CONSUMPTION
   guides/data-platform/09_STREAMING_REALTIME
   guides/data-platform/10_FEATURE_STORE_ML
   guides/data-platform/11_DATA_APIS_SHARING
   guides/data-platform/12_INTEGRATION_RECOMMENDATIONS
   guides/data-platform/13_SPEC_PLAN_RUNNER
   guides/data-platform/14_DOMAIN_MODELING
   guides/data-platform/15_REFERENCE_SERVICES
   guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT
   guides/data-platform/90_APPENDIX

.. toctree::
   :maxdepth: 2
   :caption: Planning

   planning/README
   planning/00/01_ECOSYSTEM_PLAN
   planning/00/02_SSOT_ALIGNMENT_CHECKLIST
   planning/00/03_CLOSED_LOOP_CHECKLIST
   planning/00/04_FULL_PICTURE_PROGRESS
