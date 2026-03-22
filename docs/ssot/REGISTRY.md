# REGISTRY - Document Registry (SSOT)

- **Last Updated**: 2026-03-22
- **Status**: Active
- **Role**: SSOT registry
- **Owner**: Architecture Committee
- **Reference map**: [SSOT Index](README.md)

## Purpose

> **Section Goal**: Provide a single registry for all SSOT docs and prevent drift.

The registry assigns stable Doc IDs and is the only authoritative index. All indexes reference this
registry. New documents must be registered here before they are linked elsewhere.

---

## Doc ID Scheme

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

## Domain Map (Path Prefixes)

> **Section Goal**: Provide a single SSOT map from path prefixes to domains.

| Code  | Path Prefix           | Example                                       |
| ----- | --------------------- | --------------------------------------------- |
| ROOT  | (root)                | README.md                                     |
| CORE  | core/                 | core/00/01_QUICK_START.md                     |
| ADR   | adr/                  | adr/current/ADR-001-IMMUTABILITY.md           |
| PLAN  | planning/             | planning/00/01_ECOSYSTEM_PLAN.md              |
| DATA  | guides/data-platform/ | guides/data-platform/00_INTRO/01_FAST_READ.md |
| GUIDE | guides/               | guides/reference/01_QUICK_REFERENCE.md        |

Rules:

- Longest prefix wins when multiple prefixes match.
- Add new aspects by appending a new row and registering the docs below.

---

## Governance

> **Section Goal**: Enforce SSOT, MECE, and deterministic updates.

- Every document under `docs/ssot` must appear in this registry.
- Index files are views; they must not introduce new sources of truth.
- Prefer including Doc IDs or linking to this registry in index entries.
- Status values mirror each document's metadata (ADR: `Draft`/`Accepted`/`Superseded`; non-ADR:
  `Active`/`Complete`).
- `Index` and `Template` roles are navigational, not canonical.
- Do not auto-regenerate IDs; append new entries and preserve existing IDs.
- Naming rules are enforced by SSOT-02 in
  [Runbook Registry](guides/reference/05_RUNBOOK_REGISTRY.md).

---

## Registry

### Root

| Doc ID       | Path                                                      | Role      | Status | Notes                                 |
| ------------ | --------------------------------------------------------- | --------- | ------ | ------------------------------------- |
| DOC-ROOT-001 | REGISTRY.md                                               | Registry  | Active | Document registry and version history |
| DOC-ROOT-002 | NOTICE.md                                                 | Notice    | Active | License and attribution notices       |
| DOC-ROOT-003 | README.md                                                 | Index     | Active | Main entry point and navigation       |
| DOC-ROOT-004 | 00_STRUCTURE.md                                           | Reference | Active | SSOT structure overview               |
| DOC-ROOT-005 | 00_HOW_TO_READ.md                                         | Reference | Active | User guide for navigating SSOT        |
| DOC-ROOT-012 | 00_NEXT_STEPS_ROADMAP.md                                  | Planning  | Active | Future enhancements and roadmap       |
| DOC-ROOT-013 | 00_DEPLOYMENT_CHECKLIST.md                                | Checklist | Active | Documentation portal deployment guide |
| DOC-ROOT-014 | 01_NEXT_STEPS_ROADMAP_APPENDIX.md                         | Appendix  | Active | Detailed roadmap appendix             |
| DOC-ROOT-015 | dec/README.md                                             | Index     | Active | DEC index and navigation              |
| DOC-ROOT-016 | dec/01_OPEN_SPEC_GOVERNANCE.md                            | Decision  | Active | DEC-01 OpenSpec governance            |
| DOC-ROOT-017 | dec/02_ARCHITECTURE_TOOLING_STRUCTURIZR.md                | Decision  | Active | DEC-02 Structurizr tooling decision   |
| DOC-ROOT-018 | dec/03_ARCHITECTURE_TOOLING_LIKEC4.md                     | Decision  | Active | DEC-03 LikeC4 tooling decision        |
| DOC-ROOT-019 | dec/04_ARCHITECTURE_CHECKS_PYTHON.md                      | Decision  | Active | DEC-04 Python checks decision         |
| DOC-ROOT-020 | dec/05_SUPERSEDED_SDD_TOOLING_SELECTION.md                | Decision  | Active | DEC-05 superseded SDD selection       |
| DOC-ROOT-021 | dec/06_ENTERPRISE_AGENTIC_CONTROL_PLANE.md                | Decision  | Active | DEC-06 enterprise control plane       |
| DOC-ROOT-022 | dec/07_PROVIDER_BOUNDARY_AND_SINGLE_MASTER_ENFORCEMENT.md | Decision  | Active | DEC-07 provider boundary enforcement  |
| DOC-ROOT-023 | dec/08_OPENSPEC_ONLY_SDD_TOOLCHAIN.md                     | Decision  | Active | DEC-08 OpenSpec-only SDD toolchain    |

### Core

| Doc ID       | Path                                                                                          | Role     | Status   | Notes                                 |
| ------------ | --------------------------------------------------------------------------------------------- | -------- | -------- | ------------------------------------- |
| DOC-CORE-001 | core/00/01_QUICK_START.md                                                                     | Spec     | Complete |                                       |
| DOC-CORE-002 | core/00/02_EXAMPLES_FAQ.md                                                                    | Spec     | Complete |                                       |
| DOC-CORE-003 | core/00/00_STATUS.md                                                                          | Spec     | Complete |                                       |
| DOC-CORE-025 | core/00/00_DOC_AUDIT.md                                                                       | Audit    | Active   | Doc freshness report                  |
| DOC-CORE-004 | core/01/01_LAYERS_DSL.md                                                                      | Spec     | Complete |                                       |
| DOC-CORE-005 | core/01/02_CONCURRENCY_GRAPH.md                                                               | Spec     | Complete |                                       |
| DOC-CORE-006 | core/02/01_CORE_TYPES_SPEC.md                                                                 | Spec     | Complete |                                       |
| DOC-CORE-007 | core/02/02_ADVANCED_TYPES.md                                                                  | Spec     | Complete |                                       |
| DOC-CORE-008 | core/03/01_CORE_TYPES_IMPLEMENTATION.md                                                       | Spec     | Complete |                                       |
| DOC-CORE-009 | core/03/02_DI_SYSTEM.md                                                                       | Spec     | Complete |                                       |
| DOC-CORE-010 | core/03/03_UTILITIES.md                                                                       | Spec     | Complete |                                       |
| DOC-CORE-011 | core/03/04_HOOKS_PLUGINS.md                                                                   | Spec     | Complete |                                       |
| DOC-CORE-012 | core/03/05_TESTING.md                                                                         | Spec     | Complete |                                       |
| DOC-CORE-013 | core/04/01_COMPILATION_CACHE.md                                                               | Spec     | Complete |                                       |
| DOC-CORE-014 | core/04/02_LIFECYCLE_DIAGNOSTICS.md                                                           | Spec     | Complete |                                       |
| DOC-CORE-015 | core/05/01_IMPLEMENTATION_GUIDE.md                                                            | Index    | Active   | Phase roadmap index (refactored v7.0) |
| DOC-CORE-016 | core/06/01_OPTIMIZATION_STRATEGY.md                                                           | Spec     | Complete |                                       |
| DOC-CORE-017 | core/06/02_POLICY_ENGINE.md                                                                   | Spec     | Complete |                                       |
| DOC-CORE-018 | core/README.md                                                                                | Index    | Complete |                                       |
| DOC-CORE-019 | core/05/02_PHASE1_MVP.md                                                                      | Spec     | Complete | Phase 1: MVP (10 days)                |
| DOC-CORE-020 | core/05/03_PHASE2_CORE_FEATURES.md                                                            | Spec     | Complete | Phase 2: Core Features (15 days)      |
| DOC-CORE-021 | core/05/04_PHASE3_ADVANCED.md                                                                 | Spec     | Complete | Phase 3: Advanced (8 days)            |
| DOC-CORE-022 | core/05/05_PHASE4_PRODUCTION.md                                                               | Spec     | Complete | Phase 4: Production (5 days)          |
| DOC-CORE-023 | core/00/03_EXAMPLES_FAQ_APPENDIX.md                                                           | Appendix | Active   | Examples FAQ appendix                 |
| DOC-CORE-024 | core/03/06_CORE_TYPES_IMPLEMENTATION_APPENDIX.md                                              | Appendix | Active   | Core types implementation appendix    |
| DOC-CORE-026 | core/00/01_QUICK_START/01_QUICK_NAVIGATION.md                                                 | Spec     | Active   |                                       |
| DOC-CORE-027 | core/00/01_QUICK_START/02_TABLE_OF_CONTENTS.md                                                | Spec     | Active   |                                       |
| DOC-CORE-028 | core/00/01_QUICK_START/03_0_MINIMAL_ONBOARDING_PATH_WEEK_1.md                                 | Spec     | Active   |                                       |
| DOC-CORE-029 | core/00/01_QUICK_START/04_1_WHY_THIS_FRAMEWORK.md                                             | Spec     | Active   |                                       |
| DOC-CORE-030 | core/00/01_QUICK_START/05_2_CORE_CONCEPTS.md                                                  | Spec     | Active   |                                       |
| DOC-CORE-031 | core/00/01_QUICK_START/06_3_QUICK_START.md                                                    | Spec     | Active   |                                       |
| DOC-CORE-032 | core/00/01_QUICK_START/07_4_ADR_DECISION_SUMMARY.md                                           | Spec     | Active   |                                       |
| DOC-CORE-033 | core/00/01_QUICK_START/08_5_API_REFERENCE.md                                                  | Spec     | Active   |                                       |
| DOC-CORE-034 | core/00/01_QUICK_START/09_NEXT_STEPS.md                                                       | Spec     | Active   |                                       |
| DOC-CORE-035 | core/00/03_EXAMPLES_FAQ_APPENDIX/01_6_END_TO_END_EXAMPLES.md                                  | Spec     | Active   |                                       |
| DOC-CORE-036 | core/00/03_EXAMPLES_FAQ_APPENDIX/02_8_FAQ.md                                                  | Spec     | Active   |                                       |
| DOC-CORE-037 | core/00/03_EXAMPLES_FAQ_APPENDIX/03_ADR_QUICK_INDEX.md                                        | Appendix | Active   |                                       |
| DOC-CORE-038 | core/00/03_EXAMPLES_FAQ_APPENDIX/04_GLOSSARY.md                                               | Appendix | Active   |                                       |
| DOC-CORE-039 | core/01/01_LAYERS_DSL/01_THIS_DOCUMENT_COVERS.md                                              | Spec     | Active   |                                       |
| DOC-CORE-040 | core/01/01_LAYERS_DSL/02_TARGET_AUDIENCE.md                                                   | Spec     | Active   |                                       |
| DOC-CORE-041 | core/01/01_LAYERS_DSL/03_PREREQUISITES.md                                                     | Spec     | Active   |                                       |
| DOC-CORE-042 | core/01/01_LAYERS_DSL/04_DOCUMENT_NOTES.md                                                    | Spec     | Active   |                                       |
| DOC-CORE-043 | core/01/01_LAYERS_DSL/05_1_ARCHITECTURE_OVERVIEW.md                                           | Spec     | Active   |                                       |
| DOC-CORE-044 | core/01/01_LAYERS_DSL/06_2_FIVE_LAYER_ARCHITECTURE_USER_VIEW_THREE_SEGMENTS.md                | Spec     | Active   |                                       |
| DOC-CORE-045 | core/01/01_LAYERS_DSL/07_3_CONCURRENCY_MODEL.md                                               | Spec     | Active   |                                       |
| DOC-CORE-046 | core/01/01_LAYERS_DSL/08_4_CORE_COMPONENTS.md                                                 | Spec     | Active   |                                       |
| DOC-CORE-047 | core/01/01_LAYERS_DSL/09_5_DATA_FLOW.md                                                       | Spec     | Active   |                                       |
| DOC-CORE-048 | core/01/01_LAYERS_DSL/10_NEXT_STEPS.md                                                        | Spec     | Active   |                                       |
| DOC-CORE-049 | core/02/01_CORE_TYPES_SPEC/01_THIS_DOCUMENT_COVERS.md                                         | Spec     | Active   |                                       |
| DOC-CORE-050 | core/02/01_CORE_TYPES_SPEC/02_TARGET_AUDIENCE.md                                              | Spec     | Active   |                                       |
| DOC-CORE-051 | core/02/01_CORE_TYPES_SPEC/03_PREREQUISITES.md                                                | Spec     | Active   |                                       |
| DOC-CORE-052 | core/02/01_CORE_TYPES_SPEC/04_DOCUMENT_NOTES.md                                               | Spec     | Active   |                                       |
| DOC-CORE-053 | core/02/01_CORE_TYPES_SPEC/05_0_LAYER_0_RESULT_EXPLICIT_ERROR_BOUNDARY.md                     | Spec     | Active   |                                       |
| DOC-CORE-054 | core/02/01_CORE_TYPES_SPEC/06_1_LAYER_1_EFFECT_PURE_COMPOSITION.md                            | Spec     | Active   |                                       |
| DOC-CORE-055 | core/02/01_CORE_TYPES_SPEC/07_2_LAYER_2_COMPUTATION_POLICY_WRAPPER_OVER_EFFECT_DEPENDENCIE.md | Spec     | Active   |                                       |
| DOC-CORE-056 | core/02/01_CORE_TYPES_SPEC/08_3_LAYER_4_INJECTOR_ORCHESTRATION_LAYER.md                       | Spec     | Active   |                                       |
| DOC-CORE-057 | core/02/01_CORE_TYPES_SPEC/09_4_SUPPORTING_TYPES.md                                           | Spec     | Active   |                                       |
| DOC-CORE-058 | core/02/01_CORE_TYPES_SPEC/10_NEXT_STEPS.md                                                   | Spec     | Active   |                                       |
| DOC-CORE-059 | core/04/02_LIFECYCLE_DIAGNOSTICS/01_THIS_DOCUMENT_COVERS.md                                   | Spec     | Active   |                                       |
| DOC-CORE-060 | core/04/02_LIFECYCLE_DIAGNOSTICS/02_TARGET_AUDIENCE.md                                        | Spec     | Active   |                                       |
| DOC-CORE-061 | core/04/02_LIFECYCLE_DIAGNOSTICS/03_PREREQUISITES.md                                          | Spec     | Active   |                                       |
| DOC-CORE-062 | core/04/02_LIFECYCLE_DIAGNOSTICS/04_3_CONSTRUCTOR_INJECTION.md                                | Spec     | Active   |                                       |
| DOC-CORE-063 | core/04/02_LIFECYCLE_DIAGNOSTICS/05_4_LAZY_T_CYCLE_HANDLING.md                                | Spec     | Active   |                                       |
| DOC-CORE-064 | core/04/02_LIFECYCLE_DIAGNOSTICS/06_5_LIFECYCLE_PROTOCOL.md                                   | Spec     | Active   |                                       |
| DOC-CORE-065 | core/04/02_LIFECYCLE_DIAGNOSTICS/07_6_ENHANCED_ERROR_DIAGNOSTICS.md                           | Spec     | Active   |                                       |
| DOC-CORE-066 | core/04/02_LIFECYCLE_DIAGNOSTICS/08_7_COMPLETENESS_CHECKS.md                                  | Spec     | Active   |                                       |
| DOC-CORE-067 | core/04/02_LIFECYCLE_DIAGNOSTICS/09_8_HEALTH_CHECKS_RUNTIME_TIERS.md                          | Spec     | Active   |                                       |
| DOC-CORE-068 | core/04/02_LIFECYCLE_DIAGNOSTICS/10_NEXT_STEPS.md                                             | Spec     | Active   |                                       |
| DOC-CORE-069 | core/05/02_PHASE1_MVP/01_NAVIGATION.md                                                        | Spec     | Active   |                                       |
| DOC-CORE-070 | core/05/02_PHASE1_MVP/02_DOCUMENT_PURPOSE.md                                                  | Spec     | Active   |                                       |
| DOC-CORE-071 | core/05/02_PHASE1_MVP/03_SECTION_GOAL.md                                                      | Spec     | Active   |                                       |
| DOC-CORE-072 | core/05/02_PHASE1_MVP/04_1_SCOPE.md                                                           | Spec     | Active   |                                       |
| DOC-CORE-073 | core/05/02_PHASE1_MVP/05_2_IMPLEMENTATION_TASKS.md                                            | Spec     | Active   |                                       |
| DOC-CORE-074 | core/05/02_PHASE1_MVP/06_3_PHASE_1_DELIVERABLES.md                                            | Spec     | Active   |                                       |
| DOC-CORE-075 | core/05/02_PHASE1_MVP/07_SUMMARY.md                                                           | Spec     | Active   |                                       |
| DOC-CORE-076 | core/05/05_PHASE4_PRODUCTION/01_NAVIGATION.md                                                 | Spec     | Active   |                                       |
| DOC-CORE-077 | core/05/05_PHASE4_PRODUCTION/02_DOCUMENT_PURPOSE.md                                           | Spec     | Active   |                                       |
| DOC-CORE-078 | core/05/05_PHASE4_PRODUCTION/03_SECTION_GOAL.md                                               | Spec     | Active   |                                       |
| DOC-CORE-079 | core/05/05_PHASE4_PRODUCTION/04_1_TASKS.md                                                    | Spec     | Active   |                                       |
| DOC-CORE-080 | core/05/05_PHASE4_PRODUCTION/05_2_IMPLEMENTATION_DETAILS.md                                   | Spec     | Active   |                                       |
| DOC-CORE-081 | core/05/05_PHASE4_PRODUCTION/06_3_MILESTONE_CHECKPOINTS.md                                    | Spec     | Active   |                                       |
| DOC-CORE-082 | core/05/05_PHASE4_PRODUCTION/07_4_IMPLEMENTATION_SUMMARY.md                                   | Spec     | Active   |                                       |
| DOC-CORE-083 | core/05/05_PHASE4_PRODUCTION/08_OBSERVABILITY_IMPLEMENTATION_GUIDE_ADR_011.md                 | Appendix | Active   |                                       |
| DOC-CORE-084 | core/05/05_PHASE4_PRODUCTION/09_TYPE_SYSTEM_IMPLEMENTATION_GUIDE.md                           | Appendix | Active   |                                       |
| DOC-CORE-085 | core/05/05_PHASE4_PRODUCTION/10_SUMMARY.md                                                    | Spec     | Active   |                                       |

### ADR

| Doc ID      | Path                                                                                       | Role     | Status     | Notes                                |
| ----------- | ------------------------------------------------------------------------------------------ | -------- | ---------- | ------------------------------------ |
| DOC-ADR-001 | adr/current/ADR-001-IMMUTABILITY.md                                                        | ADR      | Accepted   |                                      |
| DOC-ADR-002 | adr/current/ADR-002-EFFECT_FIVE_LAYER.md                                                   | ADR      | Accepted   |                                      |
| DOC-ADR-003 | adr/current/ADR-003-EFFECT_STANDARDIZATION.md                                              | ADR      | Accepted   |                                      |
| DOC-ADR-004 | adr/current/ADR-004-DI_RUN_RETURN.md                                                       | ADR      | Accepted   |                                      |
| DOC-ADR-005 | adr/current/ADR-005-SCOPE_ABSTRACTION.md                                                   | ADR      | Accepted   |                                      |
| DOC-ADR-006 | adr/current/ADR-006-CONSTRUCTOR_INJECTION.md                                               | ADR      | Accepted   |                                      |
| DOC-ADR-007 | adr/current/ADR-007-EXCEPTIONS_IMPLEMENTATION.md                                           | ADR      | Accepted   |                                      |
| DOC-ADR-008 | adr/current/ADR-008-BACKPORTS_INTEGRATION.md                                               | ADR      | Accepted   |                                      |
| DOC-ADR-009 | adr/current/ADR-009-TYPE_VARIABLE_MANAGEMENT.md                                            | ADR      | Accepted   |                                      |
| DOC-ADR-010 | adr/current/ADR-010-ASYNC_PROCESSING.md                                                    | ADR      | Accepted   |                                      |
| DOC-ADR-011 | adr/current/ADR-011-OBSERVABILITY_STRATEGY.md                                              | ADR      | Accepted   |                                      |
| DOC-ADR-012 | adr/current/ADR-012-THREAD_SAFETY.md                                                       | ADR      | Accepted   |                                      |
| DOC-ADR-013 | adr/current/ADR-013-PROGRESSIVE_COMPILATION.md                                             | ADR      | Accepted   |                                      |
| DOC-ADR-014 | adr/current/ADR-014-PARALLEL_RESOLUTION.md                                                 | ADR      | Accepted   |                                      |
| DOC-ADR-015 | adr/current/ADR-015-OPENTELEMETRY.md                                                       | ADR      | Accepted   |                                      |
| DOC-ADR-016 | adr/current/ADR-016-GLOBAL_CACHE.md                                                        | ADR      | Accepted   |                                      |
| DOC-ADR-017 | adr/current/ADR-017-HKT_SIMULATION.md                                                      | ADR      | Accepted   |                                      |
| DOC-ADR-018 | adr/current/ADR-018-GRAPH_PERSISTENCE.md                                                   | ADR      | Accepted   |                                      |
| DOC-ADR-019 | adr/archives/ADR-019-VISUALIZATION.md                                                      | ADR      | Superseded |                                      |
| DOC-ADR-020 | adr/current/ADR-020-ENTERPRISE_ARCHITECTURE.md                                             | ADR      | Accepted   |                                      |
| DOC-ADR-021 | adr/current/ADR-021-CONFIG_DSL_SYNTAX_SUGAR.md                                             | ADR      | Accepted   |                                      |
| DOC-ADR-022 | adr/current/ADR-022-OPERATOR_OVERLOADING.md                                                | ADR      | Accepted   |                                      |
| DOC-ADR-023 | adr/current/ADR-023-RESULT_TYPE_DEFINITION.md                                              | ADR      | Accepted   |                                      |
| DOC-ADR-024 | adr/current/ADR-024-RESULT_EXTENSIONS.md                                                   | ADR      | Accepted   |                                      |
| DOC-ADR-025 | adr/current/ADR-025-OPTIONAL-DEPENDENCIES.md                                               | ADR      | Accepted   |                                      |
| DOC-ADR-026 | adr/current/ADR-026-SERIALIZATION_STRATEGY.md                                              | ADR      | Accepted   |                                      |
| DOC-ADR-027 | adr/current/ADR-027-HOOK_CONTRACTS.md                                                      | ADR      | Accepted   |                                      |
| DOC-ADR-028 | adr/current/ADR-028-ERROR_CHANNEL_POLICY.md                                                | ADR      | Accepted   |                                      |
| DOC-ADR-029 | adr/current/ADR-029-MAPBACKEND_STRATEGY.md                                                 | ADR      | Accepted   |                                      |
| DOC-ADR-030 | adr/current/ADR-030-DEPENDENCY_KEY_POLICY.md                                               | ADR      | Accepted   |                                      |
| DOC-ADR-031 | adr/current/ADR-031-FIELD_CAPABILITY_ABSORPTION.md                                         | ADR      | Accepted   |                                      |
| DOC-ADR-032 | adr/current/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md                                         | ADR      | Accepted   |                                      |
| DOC-ADR-033 | adr/current/ADR-033-DEPENDENCY_CYCLE_POLICY.md                                             | ADR      | Accepted   |                                      |
| DOC-ADR-034 | adr/current/ADR-034-PIPELINE_DSL_SPECIFICATION.md                                          | ADR      | Accepted   |                                      |
| DOC-ADR-035 | adr/current/ADR-035-ORCHESTRATION_ADAPTER_CONTRACT.md                                      | ADR      | Accepted   |                                      |
| DOC-ADR-036 | adr/current/ADR-036-RESOURCE_LIMITS_PLACEMENT.md                                           | ADR      | Accepted   |                                      |
| DOC-ADR-037 | adr/current/ADR-037-IR_FOUNDATION_AND_AUDIT_ENVELOPE.md                                    | ADR      | Accepted   |                                      |
| DOC-ADR-038 | adr/reports/ADR_AUDIT_REPORT.md                                                            | ADR      | Active     |                                      |
| DOC-ADR-039 | adr/ADR_DEPENDENCY_MAP.md                                                                  | ADR      | Active     |                                      |
| DOC-ADR-040 | adr/ADR_INDEX.md                                                                           | ADR      | Active     |                                      |
| DOC-ADR-041 | adr/templates/ADR_TEMPLATE.md                                                              | Template | Draft      |                                      |
| DOC-ADR-042 | adr/README.md                                                                              | Index    | Active     |                                      |
| DOC-ADR-043 | adr/ADR_CODE_LINKS.md                                                                      | Registry | Active     | ADR/code bidirectional link registry |
| DOC-ADR-085 | adr/reports/ADR_AUDIT_REPORT/01_EXECUTIVE_INTENT.md                                        | Appendix | Active     |                                      |
| DOC-ADR-086 | adr/reports/ADR_AUDIT_REPORT/02_FIRST_PRINCIPLES_FRAME.md                                  | Appendix | Active     |                                      |
| DOC-ADR-087 | adr/reports/ADR_AUDIT_REPORT/03_HARD_CONSTRAINTS_AND_OPTIMIZATION_OBJECTIVES.md            | Appendix | Active     |                                      |
| DOC-ADR-088 | adr/reports/ADR_AUDIT_REPORT/04_DECISION_PRECEDENCE.md                                     | Appendix | Active     |                                      |
| DOC-ADR-089 | adr/reports/ADR_AUDIT_REPORT/05_OPTIMIZATION_MODEL.md                                      | Appendix | Active     |                                      |
| DOC-ADR-090 | adr/reports/ADR_AUDIT_REPORT/06_NON_GOALS.md                                               | Appendix | Active     |                                      |
| DOC-ADR-091 | adr/reports/ADR_AUDIT_REPORT/07_SCOPE_AND_INPUTS.md                                        | Appendix | Active     |                                      |
| DOC-ADR-092 | adr/reports/ADR_AUDIT_REPORT/08_METHOD_OVERVIEW.md                                         | Appendix | Active     |                                      |
| DOC-ADR-093 | adr/reports/ADR_AUDIT_REPORT/09_ANALYSIS_TRACE_EVIDENCE_WALKTHROUGH.md                     | Appendix | Active     |                                      |
| DOC-ADR-094 | adr/reports/ADR_AUDIT_REPORT/10_ARCHIVE_ADR_DELTA_ANALYSIS_HISTORICAL_INPUTS.md            | Appendix | Active     |                                      |
| DOC-ADR-095 | adr/reports/ADR_AUDIT_REPORT/11_CORE_INVARIANTS_NON_NEGOTIABLES.md                         | Appendix | Active     |                                      |
| DOC-ADR-096 | adr/reports/ADR_AUDIT_REPORT/12_MECE_AXES.md                                               | Appendix | Active     |                                      |
| DOC-ADR-097 | adr/reports/ADR_AUDIT_REPORT/13_MECE_AND_OVERLAP_DIAGNOSTICS.md                            | Appendix | Active     |                                      |
| DOC-ADR-098 | adr/reports/ADR_AUDIT_REPORT/14_MERGE_SPLIT_AND_NEW_ADR_ASSESSMENT.md                      | Appendix | Active     |                                      |
| DOC-ADR-099 | adr/reports/ADR_AUDIT_REPORT/15_PROOF_OBLIGATIONS_AND_QUALITY_GATES.md                     | Appendix | Active     |                                      |
| DOC-ADR-100 | adr/reports/ADR_AUDIT_REPORT/16_CI_VERIFICATION_MATRIX.md                                  | Appendix | Active     |                                      |
| DOC-ADR-101 | adr/reports/ADR_AUDIT_REPORT/17_GAP_REGISTER.md                                            | Appendix | Active     |                                      |
| DOC-ADR-102 | adr/reports/ADR_AUDIT_REPORT/18_SSOT_DRIFT_SCAN_CORE_GUIDES.md                             | Appendix | Active     |                                      |
| DOC-ADR-103 | adr/reports/ADR_AUDIT_REPORT/19_DESIGN_CORRECTIONS.md                                      | Appendix | Active     |                                      |
| DOC-ADR-104 | adr/reports/ADR_AUDIT_REPORT/20_FIELD_METAPHOR_AUDIT.md                                    | Appendix | Active     |                                      |
| DOC-ADR-105 | adr/reports/ADR_AUDIT_REPORT/21_TARGET_END_STATE_FINAL_DESIGN.md                           | Appendix | Active     |                                      |
| DOC-ADR-106 | adr/reports/ADR_AUDIT_REPORT/22_PIPELINE_DSL_AND_ORCHESTRATION_ALIGNMENT_EXTENSION_ONLY.md | Appendix | Active     |                                      |
| DOC-ADR-107 | adr/reports/ADR_AUDIT_REPORT/23_INTEGRATION_ARCHITECTURE_PATTERN_SET.md                    | Appendix | Active     |                                      |
| DOC-ADR-108 | adr/reports/ADR_AUDIT_REPORT/24_ADAPTER_TEMPLATE_CANONICAL.md                              | Appendix | Active     |                                      |
| DOC-ADR-109 | adr/reports/ADR_AUDIT_REPORT/25_MINIMAL_APP_WORKFLOW_AND_ANTI_PATTERNS.md                  | Appendix | Active     |                                      |
| DOC-ADR-110 | adr/reports/ADR_AUDIT_REPORT/26_CONSTRAINT_TO_ADR_TRACEABILITY_MATRIX.md                   | Appendix | Active     |                                      |
| DOC-ADR-111 | adr/reports/ADR_AUDIT_REPORT/27_OPTIMIZATION_MAPPING_BEFORE_TO_AFTER.md                    | Appendix | Active     |                                      |
| DOC-ADR-112 | adr/reports/ADR_AUDIT_REPORT/28_POST_029_ADRS_CURRENT.md                                   | Appendix | Active     |                                      |
| DOC-ADR-113 | adr/reports/ADR_AUDIT_REPORT/29_FINAL_ADR_SHAPE_CURRENT.md                                 | Appendix | Active     |                                      |
| DOC-ADR-114 | adr/reports/ADR_AUDIT_REPORT/30_ADR_ORDERING_PLAN.md                                       | Appendix | Active     |                                      |
| DOC-ADR-115 | adr/reports/ADR_AUDIT_REPORT/31_FUTURE_ADR_EXTENSION_GUIDE.md                              | Appendix | Active     |                                      |
| DOC-ADR-116 | adr/reports/ADR_AUDIT_REPORT/32_NEXT_STEP_PLAN_SUSTAINMENT_AND_EXPANSION.md                | Appendix | Active     |                                      |
| DOC-ADR-117 | adr/reports/ADR_AUDIT_REPORT/33_CONCLUSION.md                                              | Appendix | Active     |                                      |
| DOC-ADR-118 | adr/reports/ADR_AUDIT_REPORT/34_ACCEPTANCE_SUMMARY.md                                      | Appendix | Active     |                                      |
| DOC-ADR-119 | adr/reports/ADR_AUDIT_REPORT/35_EXECUTION_STATUS.md                                        | Appendix | Active     |                                      |
| DOC-ADR-120 | adr/current/ADR-001-IMMUTABILITY/APPENDIX.md                                               | Appendix | Active     |                                      |
| DOC-ADR-121 | adr/current/ADR-029-MAPBACKEND_STRATEGY/APPENDIX.md                                        | Appendix | Active     |                                      |

### Guides

| Doc ID        | Path                                                                                                                                  | Role   | Status | Notes                                               |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------ | ------ | --------------------------------------------------- |
| DOC-GUIDE-001 | guides/fp/01_MONAD_DECISION.md                                                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-002 | guides/perf/01_BENCHMARKS.md                                                                                                          | Guide  | Active |                                                     |
| DOC-GUIDE-003 | guides/usage/01_CODE_EXAMPLES.md                                                                                                      | Index  | Active | Example registry (refactored, 44 Example IDs)       |
| DOC-GUIDE-004 | guides/design/01_DESIGN_STYLE_GUIDE.md                                                                                                | Guide  | Active |                                                     |
| DOC-GUIDE-005 | guides/reference/02_DEVELOPER_CHEATSHEET.md                                                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-006 | guides/usage/03_ENTERPRISE_POSITIONING.md                                                                                             | Guide  | Active |                                                     |
| DOC-GUIDE-007 | guides/reference/03_GLOSSARY.md                                                                                                       | Guide  | Active |                                                     |
| DOC-GUIDE-008 | guides/design/02_GUIDE_ORGANIZATION.md                                                                                                | Guide  | Active |                                                     |
| DOC-GUIDE-009 | guides/usage/02_MIGRATION_GUIDE.md                                                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-010 | guides/reference/01_QUICK_REFERENCE.md                                                                                                | Guide  | Active |                                                     |
| DOC-GUIDE-011 | guides/README.md                                                                                                                      | Index  | Active |                                                     |
| DOC-GUIDE-012 | guides/reference/README.md                                                                                                            | Index  | Active |                                                     |
| DOC-GUIDE-013 | guides/design/README.md                                                                                                               | Index  | Active |                                                     |
| DOC-GUIDE-014 | guides/usage/README.md                                                                                                                | Index  | Active |                                                     |
| DOC-GUIDE-015 | guides/fp/README.md                                                                                                                   | Index  | Active |                                                     |
| DOC-GUIDE-016 | guides/perf/README.md                                                                                                                 | Index  | Active |                                                     |
| DOC-GUIDE-017 | guides/reference/04_TESTING_STRATEGY.md                                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-035 | guides/reference/08_CODE_QUALITY_REPORT.md                                                                                            | Report | Active | Code quality & coverage analysis                    |
| DOC-GUIDE-018 | guides/reference/05_RUNBOOK_REGISTRY.md                                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-039 | guides/reference/runbooks/README.md                                                                                                   | Index  | Active | Runbook index                                       |
| DOC-GUIDE-040 | guides/reference/runbooks/01_ENVIRONMENT_SETUP.md                                                                                     | Guide  | Active | Environment setup runbooks                          |
| DOC-GUIDE-041 | guides/reference/runbooks/02_POLICY_GATES.md                                                                                          | Guide  | Active | Policy + SSOT gates                                 |
| DOC-GUIDE-042 | guides/reference/runbooks/03_TESTS_AND_DOCS.md                                                                                        | Guide  | Active | Tests, docs, and quality gates                      |
| DOC-GUIDE-043 | guides/reference/runbooks/04_ANALYSIS_AND_ARCH.md                                                                                     | Guide  | Active | Architecture + analysis runbooks                    |
| DOC-GUIDE-044 | guides/reference/runbooks/05_SCENARIOS_AND_IR.md                                                                                      | Guide  | Active | Scenarios + IR runbooks                             |
| DOC-GUIDE-045 | guides/reference/runbooks/06_OPS_AND_DIAGNOSTICS.md                                                                                   | Guide  | Active | Ops, diagnostics, integration                       |
| DOC-GUIDE-046 | guides/reference/runbooks/07_BENCHMARKS.md                                                                                            | Guide  | Active | Benchmark runbooks                                  |
| DOC-GUIDE-047 | guides/reference/runbooks/08_MAINTENANCE_AND_SYNC.md                                                                                  | Guide  | Active | Maintenance + sync runbooks                         |
| DOC-GUIDE-048 | guides/reference/runbooks/09_JUSTFILE_AND_CI.md                                                                                       | Guide  | Active | justfile + CI runbooks                              |
| DOC-GUIDE-019 | guides/reference/06_REPO_LAYOUT.md                                                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-020 | guides/reference/07_PACKAGE_METADATA_POLICY.md                                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-021 | guides/reference/08_CLI_CONFIG_PRECEDENCE.md                                                                                          | Guide  | Active |                                                     |
| DOC-GUIDE-022 | guides/reference/09_AUTONOMOUS_EXECUTION.md                                                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-023 | guides/reference/10_IDE_TOOLING.md                                                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-036 | guides/reference/11_DOCUMENTATION_STYLE_GUIDE.md                                                                                      | Guide  | Active | Documentation style guide                           |
| DOC-GUIDE-037 | guides/reference/12_SPEC_WORKFLOW.md                                                                                                  | Guide  | Active | OpenSpec workflow                                   |
| DOC-GUIDE-038 | guides/reference/13_FORMAT_SELECTION_GUIDE.md                                                                                         | Guide  | Active | Format selection guide                              |
| DOC-GUIDE-169 | guides/reference/14_RESOURCE_URI_MIGRATION_NOTICE.md                                                                                  | Guide  | Active | Resource URI migration notice                       |
| DOC-GUIDE-170 | guides/reference/15_LEGACY_CONTROL_PLANE_UNIFIED_BASELINE.md                                                                          | Guide  | Active | Legacy control-plane unified operating baseline     |
| DOC-GUIDE-171 | guides/reference/16_AUTONOMY_FOUNDATION_ROLLOUT.md                                                                                    | Guide  | Active | Autonomy foundation rollout execution guidance      |
| DOC-GUIDE-172 | guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL.md                                                                                | Guide  | Active | First-principles governance operating model         |
| DOC-GUIDE-177 | guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL_APPENDICES.md                                                                     | Guide  | Active | Companion appendices for governance inventory       |
| DOC-GUIDE-178 | guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL_APPENDICES_CORE_SURFACES.md                                                       | Guide  | Active | Appendix part 1 (A-G) governance inventories        |
| DOC-GUIDE-179 | guides/reference/17_REPO_GOVERNANCE_OPERATING_MODEL_APPENDICES_ASSURANCE_AND_RULES.md                                                 | Guide  | Active | Appendix part 2 (H-K) governance inventories        |
| DOC-GUIDE-173 | guides/reference/18_REPO_GOVERNANCE_EXECUTIVE_BRIEF.md                                                                                | Guide  | Active | Decision-focused governance summary                 |
| DOC-GUIDE-174 | guides/reference/runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md                                                                        | Guide  | Active | Governance rollout execution and closure runbook    |
| DOC-GUIDE-175 | guides/reference/19_DOCKER_FIRST_RUNTIME_GOVERNANCE_ROADMAP.md                                                                        | Guide  | Active | Docker-first runtime governance roadmap             |
| DOC-GUIDE-176 | guides/reference/20_TEMPORAL_MIGRATION_PLAYBOOK.md                                                                                    | Guide  | Active | Temporal migration playbook                         |
| DOC-GUIDE-180 | guides/reference/21_DOCUMENTATION_OPERATING_MODEL.md                                                                                  | Guide  | Active | Reusable documentation operating model              |
| DOC-GUIDE-181 | guides/reference/22_DOCUMENTATION_SYSTEM_ADOPTION.md                                                                                  | Guide  | Active | Repository-specific documentation adoption contract |
| DOC-GUIDE-024 | guides/perf/02_RESOURCE_LIMITS_TUNING.md                                                                                              | Guide  | Active |                                                     |
| DOC-GUIDE-025 | guides/perf/03_METRICS_AGGREGATION.md                                                                                                 | Guide  | Active |                                                     |
| DOC-GUIDE-026 | guides/perf/04_CI_INTEGRATION.md                                                                                                      | Guide  | Active |                                                     |
| DOC-GUIDE-027 | guides/perf/05_MONITORING_INTEGRATION.md                                                                                              | Guide  | Active |                                                     |
| DOC-GUIDE-028 | guides/perf/06_TROUBLESHOOTING.md                                                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-049 | guides/perf/07_DASHBOARD_TEMPLATES.md                                                                                                 | Guide  | Active |                                                     |
| DOC-GUIDE-029 | guides/usage/04_BASIC_USAGE.md                                                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-030 | guides/usage/05_ADVANCED_FEATURES.md                                                                                                  | Guide  | Active |                                                     |
| DOC-GUIDE-031 | guides/usage/06_OPTIMIZATION_ERROR.md                                                                                                 | Guide  | Active |                                                     |
| DOC-GUIDE-032 | guides/usage/07_CONVENTIONS_TYPES.md                                                                                                  | Guide  | Active |                                                     |
| DOC-GUIDE-033 | guides/usage/08_APPLICATION_PATTERNS.md                                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-050 | guides/design/01_DESIGN_STYLE_GUIDE/01_TABLE_OF_CONTENTS.md                                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-051 | guides/design/01_DESIGN_STYLE_GUIDE/02_1_PAGE_LAYOUT.md                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-052 | guides/design/01_DESIGN_STYLE_GUIDE/03_SECTION_TITLE.md                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-053 | guides/design/01_DESIGN_STYLE_GUIDE/04_2_MERMAID_DIAGRAM_RULES.md                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-054 | guides/design/01_DESIGN_STYLE_GUIDE/05_3_TABLE_RULES.md                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-055 | guides/design/01_DESIGN_STYLE_GUIDE/06_4_CONTENT_BLOCKS.md                                                                            | Guide  | Active |                                                     |
| DOC-GUIDE-056 | guides/design/01_DESIGN_STYLE_GUIDE/07_5_CODE_BLOCKS.md                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-057 | guides/design/01_DESIGN_STYLE_GUIDE/08_6_ADR_DOCUMENT_STANDARDS.md                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-058 | guides/design/01_DESIGN_STYLE_GUIDE/09_7_ARCHITECTURE_DIAGRAM_PRINCIPLES.md                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-059 | guides/design/01_DESIGN_STYLE_GUIDE/10_8_DOCUMENT_QUALITY_CHECKLIST.md                                                                | Guide  | Active |                                                     |
| DOC-GUIDE-060 | guides/design/01_DESIGN_STYLE_GUIDE/11_9_FAQ.md                                                                                       | Guide  | Active |                                                     |
| DOC-GUIDE-061 | guides/design/01_DESIGN_STYLE_GUIDE/12_VERSION_HISTORY.md                                                                             | Guide  | Active |                                                     |
| DOC-GUIDE-062 | guides/perf/03_METRICS_AGGREGATION/01_OVERVIEW.md                                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-063 | guides/perf/03_METRICS_AGGREGATION/02_QUICK_START.md                                                                                  | Guide  | Active |                                                     |
| DOC-GUIDE-064 | guides/perf/03_METRICS_AGGREGATION/03_USE_CASES.md                                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-065 | guides/perf/03_METRICS_AGGREGATION/04_API_REFERENCE.md                                                                                | Guide  | Active |                                                     |
| DOC-GUIDE-066 | guides/perf/03_METRICS_AGGREGATION/05_PERCENTILE_CALCULATION.md                                                                       | Guide  | Active |                                                     |
| DOC-GUIDE-067 | guides/perf/03_METRICS_AGGREGATION/06_BEST_PRACTICES.md                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-068 | guides/perf/03_METRICS_AGGREGATION/07_TESTING.md                                                                                      | Guide  | Active |                                                     |
| DOC-GUIDE-069 | guides/perf/03_METRICS_AGGREGATION/08_PERFORMANCE_CONSIDERATIONS.md                                                                   | Guide  | Active |                                                     |
| DOC-GUIDE-070 | guides/perf/03_METRICS_AGGREGATION/09_SEE_ALSO.md                                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-071 | guides/perf/06_TROUBLESHOOTING/01_COMMON_ISSUES.md                                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-072 | guides/perf/06_TROUBLESHOOTING/02_DEBUGGING_TOOLS.md                                                                                  | Guide  | Active |                                                     |
| DOC-GUIDE-073 | guides/perf/06_TROUBLESHOOTING/03_PERFORMANCE_CHECKLIST.md                                                                            | Guide  | Active |                                                     |
| DOC-GUIDE-074 | guides/perf/06_TROUBLESHOOTING/04_GETTING_HELP.md                                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-075 | guides/perf/06_TROUBLESHOOTING/05_SEE_ALSO.md                                                                                         | Guide  | Active |                                                     |
| DOC-GUIDE-076 | guides/reference/01_QUICK_REFERENCE/01_CLI_CONFIG.md                                                                                  | Guide  | Active |                                                     |
| DOC-GUIDE-077 | guides/reference/01_QUICK_REFERENCE/02_CLI_COMPLETIONS.md                                                                             | Guide  | Active |                                                     |
| DOC-GUIDE-078 | guides/reference/01_QUICK_REFERENCE/03_CORE_CONCEPTS.md                                                                               | Guide  | Active |                                                     |
| DOC-GUIDE-079 | guides/reference/01_QUICK_REFERENCE/04_EXAMPLE_SCRIPTS.md                                                                             | Guide  | Active |                                                     |
| DOC-GUIDE-080 | guides/reference/01_QUICK_REFERENCE/05_ADR_AT_A_GLANCE.md                                                                             | Guide  | Active |                                                     |
| DOC-GUIDE-081 | guides/reference/01_QUICK_REFERENCE/06_CODE_QUICK_LOOKUP.md                                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-082 | guides/reference/01_QUICK_REFERENCE/07_CONCURRENCY_MODEL.md                                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-083 | guides/reference/01_QUICK_REFERENCE/08_PERFORMANCE_NOTES.md                                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-084 | guides/reference/01_QUICK_REFERENCE/09_POLICY_GATES_SSOT.md                                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-085 | guides/reference/01_QUICK_REFERENCE/10_FORMAT_SELECTION.md                                                                            | Guide  | Active |                                                     |
| DOC-GUIDE-086 | guides/reference/01_QUICK_REFERENCE/11_IMPLEMENTATION_TIMELINE.md                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-087 | guides/reference/01_QUICK_REFERENCE/12_QUICK_NAVIGATION.md                                                                            | Guide  | Active |                                                     |
| DOC-GUIDE-088 | guides/reference/02_DEVELOPER_CHEATSHEET/01_CORE_CONCEPTS_30_SECOND_VERSION.md                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-089 | guides/reference/02_DEVELOPER_CHEATSHEET/02_MODULE_IMPORTS.md                                                                         | Guide  | Active |                                                     |
| DOC-GUIDE-090 | guides/reference/02_DEVELOPER_CHEATSHEET/03_MODULE_LAYOUT_QUICK_RULES.md                                                              | Guide  | Active |                                                     |
| DOC-GUIDE-091 | guides/reference/02_DEVELOPER_CHEATSHEET/04_COMMON_PATTERNS.md                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-092 | guides/reference/02_DEVELOPER_CHEATSHEET/05_CLI_TROUBLESHOOTING.md                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-093 | guides/reference/02_DEVELOPER_CHEATSHEET/06_APP_LAYER_MINIMIZATION_QUICK_PICKS.md                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-094 | guides/reference/02_DEVELOPER_CHEATSHEET/07_TESTING_PATTERNS.md                                                                       | Guide  | Active |                                                     |
| DOC-GUIDE-095 | guides/reference/02_DEVELOPER_CHEATSHEET/08_INTEGRATION_TEST_ENVIRONMENT.md                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-096 | guides/reference/02_DEVELOPER_CHEATSHEET/09_DEBUGGING_TIPS.md                                                                         | Guide  | Active |                                                     |
| DOC-GUIDE-097 | guides/reference/02_DEVELOPER_CHEATSHEET/10_PERFORMANCE_TUNING.md                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-098 | guides/reference/02_DEVELOPER_CHEATSHEET/11_CONCURRENCY_SAFETY.md                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-099 | guides/reference/02_DEVELOPER_CHEATSHEET/12_ADR_QUICK_INDEX.md                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-100 | guides/reference/02_DEVELOPER_CHEATSHEET/13_DOCUMENTATION_CONSISTENCY_CHECKS_WHEN_UPDATING_ADR_CORE_DOCS.md                           | Guide  | Active |                                                     |
| DOC-GUIDE-101 | guides/reference/02_DEVELOPER_CHEATSHEET/14_PACKAGE_METADATA_CHECKS_WHEN_UPDATING_PYPROJECT_TOML.md                                   | Guide  | Active |                                                     |
| DOC-GUIDE-102 | guides/reference/02_DEVELOPER_CHEATSHEET/15_COMMON_PITFALLS.md                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-103 | guides/reference/02_DEVELOPER_CHEATSHEET/16_CODING_CONVENTIONS.md                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-104 | guides/reference/02_DEVELOPER_CHEATSHEET/17_QUICK_LINKS.md                                                                            | Guide  | Active |                                                     |
| DOC-GUIDE-105 | guides/reference/03_GLOSSARY/01_USAGE_NOTES.md                                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-106 | guides/reference/03_GLOSSARY/02_QUICK_INDEX.md                                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-107 | guides/reference/03_GLOSSARY/03_1_CORE_CONCEPTS.md                                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-108 | guides/reference/03_GLOSSARY/04_2_EFFECT_SYSTEM.md                                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-109 | guides/reference/03_GLOSSARY/05_3_ARCHITECTURE_CONCEPTS.md                                                                            | Guide  | Active |                                                     |
| DOC-GUIDE-110 | guides/reference/03_GLOSSARY/06_4_CONCURRENCY_MODEL.md                                                                                | Guide  | Active |                                                     |
| DOC-GUIDE-111 | guides/reference/03_GLOSSARY/07_5_ERROR_HANDLING.md                                                                                   | Guide  | Active |                                                     |
| DOC-GUIDE-112 | guides/reference/03_GLOSSARY/08_6_ADR_TERMINOLOGY.md                                                                                  | Guide  | Active |                                                     |
| DOC-GUIDE-113 | guides/reference/03_GLOSSARY/09_ADR_007_EXCEPTIONS_IMPLEMENTATION_STRATEGY.md                                                         | Guide  | Active |                                                     |
| DOC-GUIDE-114 | guides/reference/03_GLOSSARY/10_ARCHITECTURE_DECISION_030_USE_ADR.md                                                                  | Guide  | Active |                                                     |
| DOC-GUIDE-115 | guides/reference/03_GLOSSARY/11_7_PERFORMANCE_TERMINOLOGY.md                                                                          | Guide  | Active |                                                     |
| DOC-GUIDE-116 | guides/reference/03_GLOSSARY/12_8_TYPE_SYSTEM.md                                                                                      | Guide  | Active |                                                     |
| DOC-GUIDE-117 | guides/reference/03_GLOSSARY/13_9_TESTING_TERMINOLOGY.md                                                                              | Guide  | Active |                                                     |
| DOC-GUIDE-118 | guides/reference/03_GLOSSARY/14_DOCUMENTATION_TERMINOLOGY.md                                                                          | Guide  | Active |                                                     |
| DOC-GUIDE-119 | guides/reference/03_GLOSSARY/15_FORBIDDEN_ABBREVIATIONS.md                                                                            | Guide  | Active |                                                     |
| DOC-GUIDE-120 | guides/reference/03_GLOSSARY/16_TERMINOLOGY_QUICK_MAP_EN_GLOSS.md                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-121 | guides/reference/03_GLOSSARY/17_FAQ.md                                                                                                | Guide  | Active |                                                     |
| DOC-GUIDE-122 | guides/reference/03_GLOSSARY/18_VERSION_HISTORY.md                                                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-123 | guides/reference/03_GLOSSARY/19_TERMINOLOGY_REVIEW_PROCESS.md                                                                         | Guide  | Active |                                                     |
| DOC-GUIDE-124 | guides/usage/02_MIGRATION_GUIDE/01_OVERVIEW.md                                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-125 | guides/usage/02_MIGRATION_GUIDE/02_CORE_MIGRATION_DELTAS_0_3.md                                                                       | Guide  | Active |                                                     |
| DOC-GUIDE-126 | guides/usage/02_MIGRATION_GUIDE/03_MIGRATING_FROM_DEPENDENCY_INJECTOR.md                                                              | Guide  | Active |                                                     |
| DOC-GUIDE-127 | guides/usage/02_MIGRATION_GUIDE/04_MIGRATING_FROM_INJECTOR.md                                                                         | Guide  | Active |                                                     |
| DOC-GUIDE-128 | guides/usage/02_MIGRATION_GUIDE/05_MIGRATING_FROM_PINJECT.md                                                                          | Guide  | Active |                                                     |
| DOC-GUIDE-129 | guides/usage/02_MIGRATION_GUIDE/06_FEATURE_COMPARISON.md                                                                              | Guide  | Active |                                                     |
| DOC-GUIDE-130 | guides/usage/02_MIGRATION_GUIDE/07_ADVANCED_MIGRATION.md                                                                              | Guide  | Active |                                                     |
| DOC-GUIDE-131 | guides/usage/02_MIGRATION_GUIDE/08_FAQ.md                                                                                             | Guide  | Active |                                                     |
| DOC-GUIDE-132 | guides/usage/02_MIGRATION_GUIDE/09_MIGRATION_STRATEGY.md                                                                              | Guide  | Active |                                                     |
| DOC-GUIDE-133 | guides/usage/02_MIGRATION_GUIDE/10_ENTERPRISE_ROLLOUT_TEMPLATE.md                                                                     | Guide  | Active |                                                     |
| DOC-GUIDE-134 | guides/usage/02_MIGRATION_GUIDE/11_BEST_PRACTICES.md                                                                                  | Guide  | Active |                                                     |
| DOC-GUIDE-135 | guides/usage/02_MIGRATION_GUIDE/12_TROUBLESHOOTING.md                                                                                 | Guide  | Active |                                                     |
| DOC-GUIDE-136 | guides/usage/02_MIGRATION_GUIDE/13_NEXT_STEPS.md                                                                                      | Guide  | Active |                                                     |
| DOC-GUIDE-137 | guides/usage/02_MIGRATION_GUIDE/14_GET_HELP.md                                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-138 | guides/usage/08_APPLICATION_PATTERNS/01_DOCUMENT_NAVIGATION.md                                                                        | Guide  | Active |                                                     |
| DOC-GUIDE-139 | guides/usage/08_APPLICATION_PATTERNS/02_OVERVIEW.md                                                                                   | Guide  | Active |                                                     |
| DOC-GUIDE-140 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md                                                    | Guide  | Active |                                                     |
| DOC-GUIDE-141 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/01_REGISTRY_MODULE_PACKS.md                           | Guide  | Active |                                                     |
| DOC-GUIDE-142 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/02_TYPED_CONFIG_ADAPTER_BOUNDARY.md                   | Guide  | Active |                                                     |
| DOC-GUIDE-143 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/03_LAYERED_BASECONFIG_LOADER.md                       | Guide  | Active |                                                     |
| DOC-GUIDE-144 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/04_DEPKEY_ALIAS_MAP_TYPEKEY_NAMEKEY.md                | Guide  | Active |                                                     |
| DOC-GUIDE-145 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/05_PROVIDER_TEMPLATE_LIFECYCLE_PROTOCOL.md            | Guide  | Active |                                                     |
| DOC-GUIDE-146 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/06_RESULT_PIPELINE_COMPOSITION.md                     | Guide  | Active |                                                     |
| DOC-GUIDE-147 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/07_DATA_ONLY_HOOKS_FOR_DEBUGGING.md                   | Guide  | Active |                                                     |
| DOC-GUIDE-148 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/08_REGISTRY_OVERLAYS_ENVIRONMENT_TEST.md              | Guide  | Active |                                                     |
| DOC-GUIDE-149 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/09_TEST_HARNESS_PACK.md                               | Guide  | Active |                                                     |
| DOC-GUIDE-150 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/10_OPTIONAL_ADAPTER_SKELETON_EXTENSION_ONLY.md        | Guide  | Active |                                                     |
| DOC-GUIDE-151 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/11_DATAFRAME_IO_HELPERS_CSV_PARQUET_FEATHER.md        | Guide  | Active |                                                     |
| DOC-GUIDE-152 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/12_CONNECTOR_HELPERS_DB_AND_STREAMING.md              | Guide  | Active |                                                     |
| DOC-GUIDE-153 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/13_PACKAGE_CAPABILITY_REUSE_CURATED_DEPENDENCIES.md   | Guide  | Active |                                                     |
| DOC-GUIDE-154 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/14_PROVIDER_MANIFEST_DATA_DRIVEN_REGISTRATION.md      | Guide  | Active |                                                     |
| DOC-GUIDE-155 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/15_HOOK_PACK_SINGLE_REGISTRATION.md                   | Guide  | Active |                                                     |
| DOC-GUIDE-156 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/16_BOOTSTRAP_BLUEPRINT_EXPLICIT_ASSEMBLY.md           | Guide  | Active |                                                     |
| DOC-GUIDE-157 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/17_DECLARATIVE_SYSTEMSPEC_COMPOSITION_ROOT.md         | Guide  | Active |                                                     |
| DOC-GUIDE-158 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/18_SYSTEMSPEC_VALIDATION_DETERMINISTIC_CHECKS.md      | Guide  | Active |                                                     |
| DOC-GUIDE-159 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/19_SPEC_PACK_BUILDER_PURE_DATA.md                     | Guide  | Active |                                                     |
| DOC-GUIDE-160 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/20_SPEC_COMPOSITION_ORDER_BASE_ENV_TEST.md            | Guide  | Active |                                                     |
| DOC-GUIDE-161 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/21_VALIDATE_COMPILE_MINIMAL_PIPELINE.md               | Guide  | Active |                                                     |
| DOC-GUIDE-162 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/22_SPEC_OVERLAY_VALIDATE_COMPILE.md                   | Guide  | Active |                                                     |
| DOC-GUIDE-163 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/23_SPECISSUE_FILTER_FORMAT_MINIMAL_EXAMPLE.md         | Guide  | Active |                                                     |
| DOC-GUIDE-164 | guides/usage/08_APPLICATION_PATTERNS/03_APPLICATION_LAYER_MINIMIZATION_PATTERNS/24_SPEC_FINGERPRINT_INJECTOR_CACHE_MINIMAL_EXAMPLE.md | Guide  | Active |                                                     |
| DOC-GUIDE-165 | guides/usage/08_APPLICATION_PATTERNS/04_EXAMPLE_ID_INDEX.md                                                                           | Guide  | Active |                                                     |
| DOC-GUIDE-166 | guides/usage/08_APPLICATION_PATTERNS/05_PATTERN_CATEGORIES.md                                                                         | Guide  | Active |                                                     |
| DOC-GUIDE-167 | guides/usage/08_APPLICATION_PATTERNS/06_VERSION_HISTORY.md                                                                            | Guide  | Active |                                                     |
| DOC-GUIDE-168 | guides/usage/08_APPLICATION_PATTERNS/07_MAINTENANCE.md                                                                                | Guide  | Active |                                                     |

### Data Platform

| Doc ID       | Path                                                                                                                                                                             | Role     | Status | Notes                         |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------ | ----------------------------- |
| DOC-DATA-001 | guides/data-platform/00_INTRO/01_FAST_READ.md                                                                                                                                    | Guide    | Active |                               |
| DOC-DATA-002 | guides/data-platform/00_INTRO/02_OVERVIEW.md                                                                                                                                     | Guide    | Active |                               |
| DOC-DATA-003 | guides/data-platform/01_DSL.md                                                                                                                                                   | Guide    | Active |                               |
| DOC-DATA-004 | guides/data-platform/02_METADATA_POLICY.md                                                                                                                                       | Guide    | Active |                               |
| DOC-DATA-005 | guides/data-platform/03_ADAPTERS.md                                                                                                                                              | Guide    | Active |                               |
| DOC-DATA-006 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE.md                                                                                                                     | Guide    | Active |                               |
| DOC-DATA-007 | guides/data-platform/04_CONNECTORS/02_SCHEMA_CHECKPOINT.md                                                                                                                       | Guide    | Active |                               |
| DOC-DATA-008 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB.md                                                                                                                           | Guide    | Active |                               |
| DOC-DATA-009 | guides/data-platform/04_CONNECTORS/04_SOURCE_RESILIENCE_CHEATSHEET.md                                                                                                            | Guide    | Active |                               |
| DOC-DATA-010 | guides/data-platform/04_CONNECTORS/05_FUSION_ACCEPTANCE_CASES.md                                                                                                                 | Guide    | Active |                               |
| DOC-DATA-011 | guides/data-platform/04_CONNECTORS/06_MULTI_SINK_POC.md                                                                                                                          | Guide    | Active |                               |
| DOC-DATA-012 | guides/data-platform/04_CONNECTORS/07_DB_OBJECT_STORE_POC.md                                                                                                                     | Guide    | Active |                               |
| DOC-DATA-013 | guides/data-platform/04_CONNECTORS/09_RDBMS_DOLPHINDB_POC.md                                                                                                                     | Guide    | Active |                               |
| DOC-DATA-014 | guides/data-platform/04_CONNECTORS/10_MULTI_SOURCE_FUSION_POC.md                                                                                                                 | Guide    | Active |                               |
| DOC-DATA-015 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E.md                                                                                                                         | Guide    | Active |                               |
| DOC-DATA-016 | guides/data-platform/04_CONNECTORS/12_MEMMAP_POC.md                                                                                                                              | Guide    | Active |                               |
| DOC-DATA-017 | guides/data-platform/04_CONNECTORS/README.md                                                                                                                                     | Index    | Active |                               |
| DOC-DATA-018 | guides/data-platform/05_PIT_CDC/01_FOUNDATIONS.md                                                                                                                                | Guide    | Active |                               |
| DOC-DATA-019 | guides/data-platform/05_PIT_CDC/02_OPERATIONS_RECOVERY.md                                                                                                                        | Guide    | Active |                               |
| DOC-DATA-020 | guides/data-platform/05_PIT_CDC/03_CDC_MERGE_CHECKPOINT.md                                                                                                                       | Guide    | Active |                               |
| DOC-DATA-021 | guides/data-platform/05_PIT_CDC/04_PIT_QUERY_FAILURES.md                                                                                                                         | Guide    | Active |                               |
| DOC-DATA-022 | guides/data-platform/05_PIT_CDC/05_RDBMS_CDC_PIT_POC.md                                                                                                                          | Guide    | Active |                               |
| DOC-DATA-023 | guides/data-platform/05_PIT_CDC/06_MULTI_SOURCE_PIT_POC.md                                                                                                                       | Guide    | Active |                               |
| DOC-DATA-024 | guides/data-platform/05_PIT_CDC/07_BINLOG_CDC_PIT_POC.md                                                                                                                         | Guide    | Active |                               |
| DOC-DATA-025 | guides/data-platform/05_PIT_CDC/README.md                                                                                                                                        | Index    | Active |                               |
| DOC-DATA-026 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md                                                                                                                              | Guide    | Active |                               |
| DOC-DATA-027 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE.md                                                                                                                       | Guide    | Active |                               |
| DOC-DATA-028 | guides/data-platform/07_OPERATIONS/02_PERFORMANCE_BACKFILL.md                                                                                                                    | Guide    | Active |                               |
| DOC-DATA-029 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md                                                                                                                   | Guide    | Active |                               |
| DOC-DATA-030 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION.md                                                                                                                 | Guide    | Active |                               |
| DOC-DATA-031 | guides/data-platform/07_OPERATIONS/05_OPERATIONAL_CHECKLIST.md                                                                                                                   | Guide    | Active |                               |
| DOC-DATA-032 | guides/data-platform/07_OPERATIONS/06_INCIDENT_TEMPLATE.md                                                                                                                       | Guide    | Active |                               |
| DOC-DATA-033 | guides/data-platform/07_OPERATIONS/README.md                                                                                                                                     | Index    | Active |                               |
| DOC-DATA-034 | guides/data-platform/08_BI_CONSUMPTION.md                                                                                                                                        | Guide    | Active |                               |
| DOC-DATA-035 | guides/data-platform/09_STREAMING_REALTIME.md                                                                                                                                    | Guide    | Active |                               |
| DOC-DATA-036 | guides/data-platform/10_FEATURE_STORE_ML.md                                                                                                                                      | Guide    | Active |                               |
| DOC-DATA-037 | guides/data-platform/11_DATA_APIS_SHARING.md                                                                                                                                     | Guide    | Active |                               |
| DOC-DATA-038 | guides/data-platform/12_INTEGRATION_RECOMMENDATIONS.md                                                                                                                           | Guide    | Active |                               |
| DOC-DATA-039 | guides/data-platform/90_APPENDIX.md                                                                                                                                              | Guide    | Active |                               |
| DOC-DATA-040 | guides/data-platform/README.md                                                                                                                                                   | Index    | Active |                               |
| DOC-DATA-041 | guides/data-platform/13_SPEC_PLAN_RUNNER.md                                                                                                                                      | Guide    | Active |                               |
| DOC-DATA-042 | guides/data-platform/04_CONNECTORS/08_REDIS_SNAPSHOT_POC.md                                                                                                                      | Guide    | Active |                               |
| DOC-DATA-043 | guides/data-platform/04_CONNECTORS/13_A_SHARE_MIDLOW_FREQ_POC.md                                                                                                                 | Guide    | Active |                               |
| DOC-DATA-044 | guides/data-platform/05_PIT_CDC/08_FUNDAMENTAL_PIT_A_SHARE.md                                                                                                                    | Guide    | Active |                               |
| DOC-DATA-045 | guides/data-platform/14_DOMAIN_MODELING.md                                                                                                                                       | Guide    | Active |                               |
| DOC-DATA-046 | guides/data-platform/04_CONNECTORS/14_CSV_OPTIONS.md                                                                                                                             | Guide    | Active |                               |
| DOC-DATA-047 | guides/data-platform/15_REFERENCE_SERVICES.md                                                                                                                                    | Guide    | Active |                               |
| DOC-DATA-048 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT.md                                                                                                                              | Guide    | Active |                               |
| DOC-DATA-049 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md                                                                                                                    | Guide    | Active |                               |
| DOC-DATA-050 | guides/data-platform/05_PIT_CDC/09_CDC_MERGE_CHECKPOINT_APPENDIX.md                                                                                                              | Appendix | Active | CDC merge/checkpoint appendix |
| DOC-DATA-051 | guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md                                                                                                                             | Guide    | Active | IR execution architecture     |
| DOC-DATA-052 | guides/data-platform/00_INTRO/02_OVERVIEW/01_CONTENTS.md                                                                                                                         | Guide    | Active |                               |
| DOC-DATA-053 | guides/data-platform/00_INTRO/02_OVERVIEW/02_GOALS_AND_NON_GOALS.md                                                                                                              | Guide    | Active |                               |
| DOC-DATA-054 | guides/data-platform/00_INTRO/02_OVERVIEW/03_READER_PATHS_FAST_TRACK.md                                                                                                          | Guide    | Active |                               |
| DOC-DATA-055 | guides/data-platform/00_INTRO/02_OVERVIEW/04_TERMINOLOGY_ALIGNMENT.md                                                                                                            | Guide    | Active |                               |
| DOC-DATA-056 | guides/data-platform/00_INTRO/02_OVERVIEW/05_RUNTIME_SEMANTICS_ALIGNMENT.md                                                                                                      | Guide    | Active |                               |
| DOC-DATA-057 | guides/data-platform/00_INTRO/02_OVERVIEW/06_FIRST_PRINCIPLES.md                                                                                                                 | Guide    | Active |                               |
| DOC-DATA-058 | guides/data-platform/00_INTRO/02_OVERVIEW/07_DAO_FA_SHU_YONG_MAP.md                                                                                                              | Guide    | Active |                               |
| DOC-DATA-059 | guides/data-platform/00_INTRO/02_OVERVIEW/08_FOUNDATIONS_AND_CONSTRAINTS.md                                                                                                      | Guide    | Active |                               |
| DOC-DATA-060 | guides/data-platform/00_INTRO/02_OVERVIEW/09_OPTIMAL_BALANCE_UNDER_CONSTRAINTS.md                                                                                                | Guide    | Active |                               |
| DOC-DATA-061 | guides/data-platform/00_INTRO/02_OVERVIEW/10_INTEGRATION_STRATEGY.md                                                                                                             | Guide    | Active |                               |
| DOC-DATA-062 | guides/data-platform/00_INTRO/02_OVERVIEW/11_DATA_PLATFORM_POSITIONING.md                                                                                                        | Guide    | Active |                               |
| DOC-DATA-063 | guides/data-platform/00_INTRO/02_OVERVIEW/12_CROSS_SCENARIO_CONVERGENCE_DAO_FA_SHU_YONG.md                                                                                       | Guide    | Active |                               |
| DOC-DATA-064 | guides/data-platform/00_INTRO/02_OVERVIEW/13_UNIFIED_SUBSTRATE_SHARED_CONTRACTS.md                                                                                               | Guide    | Active |                               |
| DOC-DATA-065 | guides/data-platform/00_INTRO/02_OVERVIEW/14_ULTIMATE_FORM_END_STATE_ARCHITECTURE.md                                                                                             | Guide    | Active |                               |
| DOC-DATA-066 | guides/data-platform/00_INTRO/02_OVERVIEW/15_EVOLUTION_PATH_FROM_DATA_PLATFORM_TO_MULTI_SCENARIO_FABRIC.md                                                                       | Guide    | Active |                               |
| DOC-DATA-067 | guides/data-platform/00_INTRO/02_OVERVIEW/16_EXECUTION_ROADMAP_QUANT_PLATFORM_BATCH_FIRST_PIT_REQUIRED.md                                                                        | Guide    | Active |                               |
| DOC-DATA-068 | guides/data-platform/00_INTRO/02_OVERVIEW/17_BI_AND_CONSUMPTION.md                                                                                                               | Guide    | Active |                               |
| DOC-DATA-069 | guides/data-platform/00_INTRO/02_OVERVIEW/18_CAPABILITY_COVERAGE_MINIMUM.md                                                                                                      | Guide    | Active |                               |
| DOC-DATA-070 | guides/data-platform/00_INTRO/02_OVERVIEW/19_CAPABILITY_MAP_FULL.md                                                                                                              | Guide    | Active |                               |
| DOC-DATA-071 | guides/data-platform/00_INTRO/02_OVERVIEW/20_PLATFORM_ARCHITECTURE_OVERVIEW.md                                                                                                   | Guide    | Active |                               |
| DOC-DATA-072 | guides/data-platform/00_INTRO/02_OVERVIEW/21_ARCHITECTURE_OVERVIEW.md                                                                                                            | Guide    | Active |                               |
| DOC-DATA-073 | guides/data-platform/00_INTRO/02_OVERVIEW/22_EXTENSIBILITY_CONTRACT.md                                                                                                           | Guide    | Active |                               |
| DOC-DATA-074 | guides/data-platform/00_INTRO/02_OVERVIEW/23_RESOLVED_QUESTIONS_LOGIC.md                                                                                                         | Guide    | Active |                               |
| DOC-DATA-075 | guides/data-platform/03_ADAPTERS/01_CONTENTS.md                                                                                                                                  | Guide    | Active |                               |
| DOC-DATA-076 | guides/data-platform/03_ADAPTERS/02_TRIGGERS_AND_EVENTS.md                                                                                                                       | Guide    | Active |                               |
| DOC-DATA-077 | guides/data-platform/03_ADAPTERS/03_ADAPTER_CONTRACT_AND_MAPPING.md                                                                                                              | Guide    | Active |                               |
| DOC-DATA-078 | guides/data-platform/03_ADAPTERS/04_LOCAL_RUN_PARITY.md                                                                                                                          | Guide    | Active |                               |
| DOC-DATA-079 | guides/data-platform/03_ADAPTERS/05_OPTIONAL_ADAPTER_HOOKS_AIRFLOW_DAGSTER_PREFECT_DOLPHINSCHEDU.md                                                                              | Guide    | Active |                               |
| DOC-DATA-080 | guides/data-platform/03_ADAPTERS/06_PIPELINE_VALIDATION_OPTIONAL.md                                                                                                              | Guide    | Active |                               |
| DOC-DATA-081 | guides/data-platform/03_ADAPTERS/07_EXTENSION_PACKAGING_PROPOSED.md                                                                                                              | Guide    | Active |                               |
| DOC-DATA-082 | guides/data-platform/03_ADAPTERS/08_ADAPTER_TEST_MATRIX_MINIMAL.md                                                                                                               | Guide    | Active |                               |
| DOC-DATA-083 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE/01_CONTENTS.md                                                                                                         | Guide    | Active |                               |
| DOC-DATA-084 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE/02_COMPUTE_AND_DATAFRAME_INTEGRATIONS.md                                                                               | Guide    | Active |                               |
| DOC-DATA-085 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE/03_DISTRIBUTED_RESULT_BOUNDARIES.md                                                                                    | Guide    | Active |                               |
| DOC-DATA-086 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE/04_DATA_FLOW_MAPPING_DASK_RAY_POLARS_ARROW.md                                                                          | Guide    | Active |                               |
| DOC-DATA-087 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE/05_DATA_CARRIER_PATTERNS_QUICK.md                                                                                      | Guide    | Active |                               |
| DOC-DATA-088 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE/06_DISTRIBUTED_RETRY_AND_IDEMPOTENCY.md                                                                                | Guide    | Active |                               |
| DOC-DATA-089 | guides/data-platform/04_CONNECTORS/01_DISTRIBUTED_COMPUTE/07_DISTRIBUTED_EXECUTION_CHEATSHEET.md                                                                                 | Guide    | Active |                               |
| DOC-DATA-090 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/01_CONTENTS.md                                                                                                               | Guide    | Active |                               |
| DOC-DATA-091 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING.md                                                                                       | Guide    | Active |                               |
| DOC-DATA-092 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/01_RESOURCE_RESOLUTION_BEHAVIOR_SUMMARY.md                                               | Guide    | Active |                               |
| DOC-DATA-093 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/02_SEPARATION_OF_CONCERNS_SQL_FIRST.md                                                   | Guide    | Active |                               |
| DOC-DATA-094 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/03_ADAPTER_EXECUTION_AND_PARAMETER_BINDING.md                                            | Guide    | Active |                               |
| DOC-DATA-095 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/04_PROVIDER_WIRING_FRAMEWORK.md                                                          | Guide    | Active |                               |
| DOC-DATA-096 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/05_SQL_OUTPUT_MAPPING_IO_MANAGERS.md                                                     | Guide    | Active |                               |
| DOC-DATA-097 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/06_EXTRACT_AND_LOAD_SKELETON_CODE_AS_CONFIG.md                                           | Guide    | Active |                               |
| DOC-DATA-098 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/07_CONNECTOR_TYPE_MATRIX.md                                                              | Guide    | Active |                               |
| DOC-DATA-099 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/08_DOLPHINDB_WAREHOUSE_METADATA_SSOT.md                                                  | Guide    | Active |                               |
| DOC-DATA-100 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/09_DOLPHINDB_ECOSYSTEM_CONSTRAINTS_SSOT.md                                               | Guide    | Active |                               |
| DOC-DATA-101 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/10_ETL_RECIPES_MINIMAL_DSL.md                                                            | Guide    | Active |                               |
| DOC-DATA-102 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/11_API_RELIABILITY_HTTP_SOURCE.md                                                        | Guide    | Active |                               |
| DOC-DATA-103 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/12_CONNECTOR_CONTRACT_MINIMAL.md                                                         | Guide    | Active |                               |
| DOC-DATA-104 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/13_SQL_TO_DOLPHINDB_ELT_PATTERN.md                                                       | Guide    | Active |                               |
| DOC-DATA-105 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/14_MULTI_SOURCE_FUSION_MINIMAL_DSL.md                                                    | Guide    | Active |                               |
| DOC-DATA-106 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING/15_MULTI_SOURCE_MERGE_AND_CONFLICT_POLICY.md                                             | Guide    | Active |                               |
| DOC-DATA-107 | guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/03_DOLPHINDB_IN_DATABASE_TRANSFORM.md                                                                                        | Guide    | Active |                               |
| DOC-DATA-108 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/01_CONTENTS.md                                                                                                             | Guide    | Active |                               |
| DOC-DATA-109 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/02_PURPOSE.md                                                                                                              | Guide    | Active |                               |
| DOC-DATA-110 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/03_SCENARIO_SNAPSHOT.md                                                                                                    | Guide    | Active |                               |
| DOC-DATA-111 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/04_END_TO_END_FLOW.md                                                                                                      | Guide    | Active |                               |
| DOC-DATA-112 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/05_DATA_MODEL_PIT_FACTOR.md                                                                                                | Guide    | Active |                               |
| DOC-DATA-113 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/06_PIPELINE_DSL_PYTHON.md                                                                                                  | Guide    | Active |                               |
| DOC-DATA-114 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/07_DOLPHINDB_SCRIPT.md                                                                                                     | Guide    | Active |                               |
| DOC-DATA-115 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/08_EXECUTION_DOCKER_ENV_RUN.md                                                                                             | Guide    | Active |                               |
| DOC-DATA-116 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/09_EXECUTION_RECORD_LOCAL.md                                                                                               | Guide    | Active |                               |
| DOC-DATA-117 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/10_VALIDATION_CHECKLIST.md                                                                                                 | Guide    | Active |                               |
| DOC-DATA-118 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/11_ORCHESTRATION_AND_RESEARCHER_FLOW.md                                                                                    | Guide    | Active |                               |
| DOC-DATA-119 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/12_EVIDENCE_BUNDLE.md                                                                                                      | Guide    | Active |                               |
| DOC-DATA-120 | guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E/13_RUN_EVIDENCE_LOCAL_AIRFLOW_3_2026_02_09.md                                                                              | Guide    | Active |                               |
| DOC-DATA-121 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/01_CONTENTS.md                                                                                                                  | Guide    | Active |                               |
| DOC-DATA-122 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/02_OBSERVABILITY_METRIC_NAMES_MINIMAL.md                                                                                        | Guide    | Active |                               |
| DOC-DATA-123 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/03_SIGNALS_REGISTRY_AND_NAMING_MINIMAL.md                                                                                       | Guide    | Active |                               |
| DOC-DATA-124 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/04_HOT_PATH_SIGNAL_NAMES_MINIMAL.md                                                                                             | Guide    | Active |                               |
| DOC-DATA-125 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/05_DATA_QUALITY_PROFILING_AND_DRIFT_MONITORING_MINIMAL.md                                                                       | Guide    | Active |                               |
| DOC-DATA-126 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/06_MULTI_TENANT_ISOLATION_MINIMAL.md                                                                                            | Guide    | Active |                               |
| DOC-DATA-127 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/07_CROSS_TENANT_AUDIT_AND_REPORTING.md                                                                                          | Guide    | Active |                               |
| DOC-DATA-128 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/08_ACCESS_CONTROL_AND_VISIBILITY_RBAC.md                                                                                        | Guide    | Active |                               |
| DOC-DATA-129 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/09_DATA_MAP_ACCESS_CONTROL_MATRIX.md                                                                                            | Guide    | Active |                               |
| DOC-DATA-130 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/10_ACCESS_CONTROL_MODEL_RBAC_ABAC.md                                                                                            | Guide    | Active |                               |
| DOC-DATA-131 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/11_AUDIT_AND_COMPLIANCE_EVENTS_SCHEMA_RETENTION.md                                                                              | Guide    | Active |                               |
| DOC-DATA-132 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/12_DATA_ACCESS_CONTROL_DATASET_LEVEL.md                                                                                         | Guide    | Active |                               |
| DOC-DATA-133 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/13_FIELD_LEVEL_MASKING_TEMPLATE_MINIMAL.md                                                                                      | Guide    | Active |                               |
| DOC-DATA-134 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/14_ACCESS_REQUEST_AND_POLICY_LIFECYCLE_MINIMAL.md                                                                               | Guide    | Active |                               |
| DOC-DATA-135 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/15_AUDIT_FAILURE_HANDLING.md                                                                                                    | Guide    | Active |                               |
| DOC-DATA-136 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/16_AUDIT_QUERY_KEYS_MINIMAL_INDEXES.md                                                                                          | Guide    | Active |                               |
| DOC-DATA-137 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/17_DATA_QUALITY_OBSERVABILITY_CATALOG_LINEAGE.md                                                                                | Guide    | Active |                               |
| DOC-DATA-138 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/18_DATA_MAP_AND_LINEAGE_VISUALIZATION.md                                                                                        | Guide    | Active |                               |
| DOC-DATA-139 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/19_REFERENCE_SERVICES_LOCAL.md                                                                                                  | Guide    | Active |                               |
| DOC-DATA-140 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/20_DATA_MAP_QUALITY_CHECKS_MINIMAL.md                                                                                           | Guide    | Active |                               |
| DOC-DATA-141 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/21_DATA_MAP_HEALTH_EXTENSIONS_HOT_PATH.md                                                                                       | Guide    | Active |                               |
| DOC-DATA-142 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/22_IMPACT_ANALYSIS_AND_CHANGE_BLAST_RADIUS.md                                                                                   | Guide    | Active |                               |
| DOC-DATA-143 | guides/data-platform/06_GOVERNANCE_OBSERVABILITY/23_EVIDENCE_BUNDLE.md                                                                                                           | Guide    | Active |                               |
| DOC-DATA-144 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/01_CONTENTS.md                                                                                                           | Guide    | Active |                               |
| DOC-DATA-145 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/02_PLATFORM_KPIS_AND_SLOS.md                                                                                             | Guide    | Active |                               |
| DOC-DATA-146 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/03_SLI_SLA_DASHBOARD_TEMPLATE_MINIMAL.md                                                                                 | Guide    | Active |                               |
| DOC-DATA-147 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/04_TIER_BASED_OVERRIDES_MINIMAL.md                                                                                       | Guide    | Active |                               |
| DOC-DATA-148 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/05_UNIFIED_RESOURCE_POLICY_COMPUTE_IO.md                                                                                 | Guide    | Active |                               |
| DOC-DATA-149 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/06_WORKLOAD_CLASSIFICATION_AND_SCHEDULING_MINIMAL.md                                                                     | Guide    | Active |                               |
| DOC-DATA-150 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/07_TENANT_MIGRATION_AND_MERGE.md                                                                                         | Guide    | Active |                               |
| DOC-DATA-151 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/08_SCRIPT_REGISTRY_AND_PROMOTION.md                                                                                      | Guide    | Active |                               |
| DOC-DATA-152 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/09_SCRIPT_HASH_PINNING_AND_ROLLBACK.md                                                                                   | Guide    | Active |                               |
| DOC-DATA-153 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/10_SCRIPT_REGISTRY_CONTRACT_MINIMAL.md                                                                                   | Guide    | Active |                               |
| DOC-DATA-154 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/11_INTEGRATION_ROLLOUT_RUNBOOK_MINIMAL.md                                                                                | Guide    | Active |                               |
| DOC-DATA-155 | guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE/12_RACI_REGISTRY_ORCHESTRATION_RUNTIME.md                                                                                | Guide    | Active |                               |
| DOC-DATA-156 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/01_CONTENTS.md                                                                                                       | Guide    | Active |                               |
| DOC-DATA-157 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md                                                                    | Guide    | Active |                               |
| DOC-DATA-158 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/01_1_DATA_CONTRACT_AND_CHANGE_GOVERNANCE.md                           | Guide    | Active |                               |
| DOC-DATA-159 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/02_2_CONTRACT_CHANGE_FLOW_APPROVAL_CANARY_ROLLBACK.md                 | Guide    | Active |                               |
| DOC-DATA-160 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/03_2_1_CONTRACT_TEST_SUITE_AND_CI_GATE_MINIMAL.md                     | Guide    | Active |                               |
| DOC-DATA-161 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/04_3_END_TO_END_RECONCILIATION_AND_ACCEPTANCE.md                      | Guide    | Active |                               |
| DOC-DATA-162 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/05_3_1_QUALITY_GATE_CHECKLIST_MINIMAL.md                              | Guide    | Active |                               |
| DOC-DATA-163 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/06_3_2_RECONCILIATION_PIPELINE_MINIMAL.md                             | Guide    | Active |                               |
| DOC-DATA-164 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/07_4_SECURITY_AND_COMPLIANCE_BASELINE.md                              | Guide    | Active |                               |
| DOC-DATA-165 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/08_4_1_DATA_EXPORT_COMPLIANCE_GATE_MINIMAL.md                         | Guide    | Active |                               |
| DOC-DATA-166 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/09_4_2_DATA_RETENTION_DELETION_AND_LEGAL_HOLD_MINIMAL.md              | Guide    | Active |                               |
| DOC-DATA-167 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/10_4_3_DATA_LEAK_AND_COMPLIANCE_INCIDENT_RESPONSE_MINIMAL.md          | Guide    | Active |                               |
| DOC-DATA-168 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/11_4_4_CREDENTIAL_LIFECYCLE_MANAGEMENT_MINIMAL.md                     | Guide    | Active |                               |
| DOC-DATA-169 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/12_4_5_BREAK_GLASS_ACCESS_MINIMAL.md                                  | Guide    | Active |                               |
| DOC-DATA-170 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/13_5_COMPLIANCE_EVIDENCE_CHECKLIST.md                                 | Guide    | Active |                               |
| DOC-DATA-171 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/14_5_1_ACCESS_REVIEW_MINIMAL_TEMPLATE.md                              | Guide    | Active |                               |
| DOC-DATA-172 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/15_6_GOVERNANCE_ACCESS_FLOW.md                                        | Guide    | Active |                               |
| DOC-DATA-173 | guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/16_6_1_CROSS_TEAM_SHARING_AGREEMENT_MINIMAL.md                        | Guide    | Active |                               |
| DOC-DATA-174 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/01_CONTENTS.md                                                                                                     | Guide    | Active |                               |
| DOC-DATA-175 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md                                                                | Guide    | Active |                               |
| DOC-DATA-176 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/01_1_AUTOMATED_REGRESSION_AND_REPLAY_TESTING.md                   | Guide    | Active |                               |
| DOC-DATA-177 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/02_2_ALERTING_STRATEGY_AND_TIERING.md                             | Guide    | Active |                               |
| DOC-DATA-178 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/03_3_INTEGRATION_GO_LIVE_CHECKLIST_MINIMUM.md                     | Guide    | Active |                               |
| DOC-DATA-179 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/04_3_1_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md                    | Guide    | Active |                               |
| DOC-DATA-180 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/05_3_2_PRODUCTION_CHANGE_GATE_MINIMAL.md                          | Guide    | Active |                               |
| DOC-DATA-181 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/06_3_3_DATA_PRODUCT_RELEASE_FLOW_L1_L2_L3.md                      | Guide    | Active |                               |
| DOC-DATA-182 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/07_3_4_RESPONSIBILITY_MATRIX_MINIMAL.md                           | Guide    | Active |                               |
| DOC-DATA-183 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/08_3_5_GRAY_RELEASE_AND_DUAL_WRITE_STRATEGY_MINIMAL.md            | Guide    | Active |                               |
| DOC-DATA-184 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/09_3_6_CHANGE_ANNOUNCEMENT_AND_SUBSCRIBER_CONFIRMATION_MINIMAL.md | Guide    | Active |                               |
| DOC-DATA-185 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/10_4_UNIFIED_RESPONSE_MATRIX.md                                   | Guide    | Active |                               |
| DOC-DATA-186 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/11_4_COST_CONTROLS_AND_FINOPS.md                                  | Guide    | Active |                               |
| DOC-DATA-187 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/12_4_1_RESOURCE_ISOLATION_AND_QUOTAS_MINIMAL.md                   | Guide    | Active |                               |
| DOC-DATA-188 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/13_4_2_COST_ANOMALY_DETECTION_AND_BUDGET_ALERTS_MINIMAL.md        | Guide    | Active |                               |
| DOC-DATA-189 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/14_5_PERFORMANCE_AND_CAPACITY_BASELINE.md                         | Guide    | Active |                               |
| DOC-DATA-190 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/15_5_1_MONITORING_DASHBOARD_LAYOUT_MINIMUM.md                     | Guide    | Active |                               |
| DOC-DATA-191 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/16_6_DATA_PRODUCT_METRICS.md                                      | Guide    | Active |                               |
| DOC-DATA-192 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/17_7_SELF_SERVE_PORTAL_AND_UX.md                                  | Guide    | Active |                               |
| DOC-DATA-193 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/18_8_CONNECTOR_CONSISTENCY_STANDARD.md                            | Guide    | Active |                               |
| DOC-DATA-194 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/19_8_1_SOURCE_FAILOVER_AND_DEGRADATION_MINIMAL.md                 | Guide    | Active |                               |
| DOC-DATA-195 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/20_8_2_FAILOVER_DEGRADE_RUNBOOK_MINIMAL.md                        | Guide    | Active |                               |
| DOC-DATA-196 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/21_8_3_FAILOVER_DRILL_PLAN_QUARTERLY_MINIMAL.md                   | Guide    | Active |                               |
| DOC-DATA-197 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/22_8_4_FAILOVER_ALERTING_POLICY_ENV_TIER_MINIMAL.md               | Guide    | Active |                               |
| DOC-DATA-198 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/23_8_5_SOURCE_FAILOVER_DASHBOARD_MINIMAL.md                       | Guide    | Active |                               |
| DOC-DATA-199 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/24_8_6_BACKUP_SNAPSHOT_AND_RESTORE_MINIMAL.md                     | Guide    | Active |                               |
| DOC-DATA-200 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/25_8_7_STREAMING_HA_AND_SUBSCRIPTION_FAILOVER_MINIMAL.md          | Guide    | Active |                               |
| DOC-DATA-201 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/26_8_8_VENDOR_SLA_AND_BACKUP_MAPPING_MINIMAL.md                   | Guide    | Active |                               |
| DOC-DATA-202 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/27_8_9_CROSS_REGION_AND_DATA_SOVEREIGNTY_MINIMAL.md               | Guide    | Active |                               |
| DOC-DATA-203 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/28_8_10_CHAOS_DRILLS_AND_FAULT_INJECTION_MINIMAL.md               | Guide    | Active |                               |
| DOC-DATA-204 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/29_9_ORCHESTRATOR_IMPLEMENTATION_CHECKLIST.md                     | Guide    | Active |                               |
| DOC-DATA-205 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/30_ORCHESTRATOR_DIFFERENCES_QUICK.md                              | Guide    | Active |                               |
| DOC-DATA-206 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/31_MULTI_CLOUD_AND_MULTI_ENV_MIGRATION.md                         | Guide    | Active |                               |
| DOC-DATA-207 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/32_MIGRATION_RUNBOOK_FLOW_CUTOVER_ROLLBACK.md                     | Guide    | Active |                               |
| DOC-DATA-208 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/33_DEV_TEST_PROD_PROMOTION_GATES.md                               | Guide    | Active |                               |
| DOC-DATA-209 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/34_RELEASE_EVENT_STREAM_PUBLISH_AND_ROLLBACK.md                   | Guide    | Active |                               |
| DOC-DATA-210 | guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/35_DATA_MAP_OPERATIONS_REFRESH_GAP_DETECTION_OWNERSHIP_SYNC.md    | Guide    | Active |                               |
| DOC-DATA-211 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/01_CONTENTS.md                                                                                                        | Guide    | Active |                               |
| DOC-DATA-212 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/02_SCOPE.md                                                                                                           | Guide    | Active |                               |
| DOC-DATA-213 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/03_SLOS_AND_BUDGET.md                                                                                                 | Guide    | Active |                               |
| DOC-DATA-214 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/04_ERROR_BUDGET_AND_GO_NO_GO_MINIMAL.md                                                                               | Guide    | Active |                               |
| DOC-DATA-215 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/05_SIGNALS_AND_DASHBOARDS.md                                                                                          | Guide    | Active |                               |
| DOC-DATA-216 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/06_ALERT_TIERING.md                                                                                                   | Guide    | Active |                               |
| DOC-DATA-217 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/07_CONSUMER_SLO_MAPPING.md                                                                                            | Guide    | Active |                               |
| DOC-DATA-218 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/08_DATASET_OVERRIDES.md                                                                                               | Guide    | Active |                               |
| DOC-DATA-219 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/09_AUDIT_PAYLOAD_TEMPLATE.md                                                                                          | Guide    | Active |                               |
| DOC-DATA-220 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/10_DATA_MAP_STATUS_TEMPLATE.md                                                                                        | Guide    | Active |                               |
| DOC-DATA-221 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/11_DATASET_HEALTH_SCORE.md                                                                                            | Guide    | Active |                               |
| DOC-DATA-222 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/12_HEALTH_ALERT_ROUTING_MINIMAL.md                                                                                    | Guide    | Active |                               |
| DOC-DATA-223 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/13_BACKLOG_LIMIT_BASELINES.md                                                                                         | Guide    | Active |                               |
| DOC-DATA-224 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/14_OVERRIDE_APPROVAL_CHECKLIST.md                                                                                     | Guide    | Active |                               |
| DOC-DATA-225 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/15_ESCALATION_PLAYBOOK.md                                                                                             | Guide    | Active |                               |
| DOC-DATA-226 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/16_INCIDENT_COMMUNICATIONS.md                                                                                         | Guide    | Active |                               |
| DOC-DATA-227 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/17_DEGRADATION_LADDER.md                                                                                              | Guide    | Active |                               |
| DOC-DATA-228 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/18_BACKFILL_AND_RECONCILE.md                                                                                          | Guide    | Active |                               |
| DOC-DATA-229 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/19_FAILOVER_AND_RESILIENCE.md                                                                                         | Guide    | Active |                               |
| DOC-DATA-230 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/20_DAILY_CHECKLIST.md                                                                                                 | Guide    | Active |                               |
| DOC-DATA-231 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/21_OWNERSHIP_AND_ON_CALL.md                                                                                           | Guide    | Active |                               |
| DOC-DATA-232 | guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK/22_RELATED_REFERENCES.md                                                                                              | Guide    | Active |                               |
| DOC-DATA-233 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/01_CONTENTS.md                                                                                                                  | Guide    | Active |                               |
| DOC-DATA-234 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/02_SCOPE_AND_INPUTS.md                                                                                                          | Guide    | Active |                               |
| DOC-DATA-235 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/03_ARCHITECTURE_ASSESSMENT.md                                                                                                   | Guide    | Active |                               |
| DOC-DATA-236 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/04_CORE_VALUE_AND_DESIGN_HIGHLIGHTS.md                                                                                          | Guide    | Active |                               |
| DOC-DATA-237 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/05_ENTERPRISE_VALUE.md                                                                                                          | Guide    | Active |                               |
| DOC-DATA-238 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/06_QUANT_SCENARIO_FIT_PROS_AND_CONS.md                                                                                          | Guide    | Active |                               |
| DOC-DATA-239 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/07_TARGET_ARCHITECTURE.md                                                                                                       | Guide    | Active |                               |
| DOC-DATA-240 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/08_DATA_FLOW_AND_STORAGE.md                                                                                                     | Guide    | Active |                               |
| DOC-DATA-241 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/09_SERVING_STRATEGY_AND_CONSUMER_SLAS.md                                                                                        | Guide    | Active |                               |
| DOC-DATA-242 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/10_DATA_TIERING_AND_RETENTION.md                                                                                                | Guide    | Active |                               |
| DOC-DATA-243 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/11_DATASET_SCALE_PLAN_200_1000.md                                                                                               | Guide    | Active |                               |
| DOC-DATA-244 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/12_RETENTION_AND_COST_ENVELOPE.md                                                                                               | Guide    | Active |                               |
| DOC-DATA-245 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/13_HOT_PATH_5S_AND_PATCH_SEMANTICS.md                                                                                           | Guide    | Active |                               |
| DOC-DATA-246 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/14_HOT_PATH_METADATA_TEMPLATE.md                                                                                                | Guide    | Active |                               |
| DOC-DATA-247 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/15_L2_L3_METADATA_TEMPLATES.md                                                                                                  | Guide    | Active |                               |
| DOC-DATA-248 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/16_PIT_BACKFILL_RUN_TEMPLATE.md                                                                                                 | Guide    | Active |                               |
| DOC-DATA-249 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/17_PIT_BACKFILL_ACCEPTANCE_GATES.md                                                                                             | Guide    | Active |                               |
| DOC-DATA-250 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/18_DOLPHINDB_DDL_HOT_PATH.md                                                                                                    | Guide    | Active |                               |
| DOC-DATA-251 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/19_ORCHESTRATION_SKELETONS_HOT_AND_COLD.md                                                                                      | Guide    | Active |                               |
| DOC-DATA-252 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/20_GOVERNANCE_LINEAGE_DATA_MAP_DEFINITIONS.md                                                                                   | Guide    | Active |                               |
| DOC-DATA-253 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/21_MULTI_TENANCY_AND_ACCESS_CONTROL.md                                                                                          | Guide    | Active |                               |
| DOC-DATA-254 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/22_FIELD_LEVEL_REDACTION_MATRIX.md                                                                                              | Guide    | Active |                               |
| DOC-DATA-255 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/23_SLA_RUNBOOK_AND_DEGRADATION.md                                                                                               | Guide    | Active |                               |
| DOC-DATA-256 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/24_CONCRETE_EXAMPLES_FRAMEWORK_IN_ACTION.md                                                                                     | Guide    | Active |                               |
| DOC-DATA-257 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/25_TEAM_PLAN_12_TO_15_NO_LEADER.md                                                                                              | Guide    | Active |                               |
| DOC-DATA-258 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/26_TEAM_WITH_AGENTS_AND_FRONTIER_TECH.md                                                                                        | Guide    | Active |                               |
| DOC-DATA-259 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/27_COST_MODEL_FIRST_TIER_TOP_QUANT.md                                                                                           | Guide    | Active |                               |
| DOC-DATA-260 | guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT/28_NEXT_STEPS.md                                                                                                                | Guide    | Active |                               |
| DOC-DATA-261 | guides/data-platform/90_APPENDIX/01_CONTENTS.md                                                                                                                                  | Guide    | Active |                               |
| DOC-DATA-262 | guides/data-platform/90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md                                                                                                                  | Appendix | Active |                               |
| DOC-DATA-263 | guides/data-platform/90_APPENDIX/03_POLICY_VALIDATION_METADATA_LINT.md                                                                                                           | Appendix | Active |                               |
| DOC-DATA-264 | guides/data-platform/90_APPENDIX/04_POLICY_COMPATIBILITY_MATRIX.md                                                                                                               | Appendix | Active |                               |
| DOC-DATA-265 | guides/data-platform/90_APPENDIX/05_ADAPTER_POLICY_IMPLEMENTATION.md                                                                                                             | Appendix | Active |                               |
| DOC-DATA-266 | guides/data-platform/90_APPENDIX/06_METADATA_EXAMPLE_FULL_ETL.md                                                                                                                 | Appendix | Active |                               |
| DOC-DATA-267 | guides/data-platform/90_APPENDIX/07_POLICY_ENFORCEMENT_FLOW.md                                                                                                                   | Appendix | Active |                               |
| DOC-DATA-268 | guides/data-platform/90_APPENDIX/08_ADAPTER_POLICY_SNIPPETS.md                                                                                                                   | Appendix | Active |                               |
| DOC-DATA-269 | guides/data-platform/90_APPENDIX/09_END_TO_END_METADATA_THREADING.md                                                                                                             | Appendix | Active |                               |
| DOC-DATA-270 | guides/data-platform/90_APPENDIX/10_POLICY_CONFLICT_RESOLUTION.md                                                                                                                | Appendix | Active |                               |
| DOC-DATA-271 | guides/data-platform/90_APPENDIX/11_POLICY_VALIDATION_WORKFLOW.md                                                                                                                | Appendix | Active |                               |
| DOC-DATA-272 | guides/data-platform/90_APPENDIX/12_POLICY_COMPLIANCE_CHECKLIST.md                                                                                                               | Appendix | Active |                               |
| DOC-DATA-273 | guides/data-platform/90_APPENDIX/13_CANONICAL_EXAMPLES.md                                                                                                                        | Appendix | Active |                               |
| DOC-DATA-274 | guides/data-platform/90_APPENDIX/14_DATA_MAP_EXPORTS_AND_EXAMPLES.md                                                                                                             | Appendix | Active |                               |
| DOC-DATA-275 | guides/data-platform/90_APPENDIX/15_IMPACT_ANALYSIS_REPORT_TEMPLATE.md                                                                                                           | Appendix | Active |                               |
| DOC-DATA-276 | guides/data-platform/90_APPENDIX/16_DATA_MAP_HEALTH_EXTENSION_OPTIONAL.md                                                                                                        | Appendix | Active |                               |
| DOC-DATA-277 | guides/data-platform/90_APPENDIX/17_ACCESS_REVIEW_TEMPLATE_MINIMAL.md                                                                                                            | Appendix | Active |                               |
| DOC-DATA-278 | guides/data-platform/90_APPENDIX/18_OPS_REPORT_TEMPLATE_MINIMAL.md                                                                                                               | Appendix | Active |                               |
| DOC-DATA-279 | guides/data-platform/90_APPENDIX/19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md                                                                                                  | Appendix | Active |                               |
| DOC-DATA-280 | guides/data-platform/90_APPENDIX/20_SIGNAL_DICTIONARY_MINIMAL.md                                                                                                                 | Appendix | Active |                               |
| DOC-DATA-281 | guides/data-platform/90_APPENDIX/21_DEFAULT_THRESHOLDS_MINIMAL.md                                                                                                                | Appendix | Active |                               |
| DOC-DATA-282 | guides/data-platform/90_APPENDIX/22_TIER_TO_THRESHOLD_MATRIX_MINIMAL.md                                                                                                          | Appendix | Active |                               |
| DOC-DATA-283 | guides/data-platform/90_APPENDIX/23_TEMPLATE_TO_ACCEPTANCE_MAPPING_MINIMAL.md                                                                                                    | Appendix | Active |                               |
| DOC-DATA-284 | guides/data-platform/90_APPENDIX/24_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md                                                                                                      | Appendix | Active |                               |
| DOC-DATA-285 | guides/data-platform/90_APPENDIX/25_SOURCE_FAILOVER_AUDIT_PAYLOAD_MINIMAL.md                                                                                                     | Appendix | Active |                               |
| DOC-DATA-286 | guides/data-platform/90_APPENDIX/26_CSV_PARAMS_FILE_OBJECT_STORE.md                                                                                                              | Appendix | Active |                               |
| DOC-DATA-287 | guides/data-platform/90_APPENDIX/27_UNIFIED_SUBSTRATE_MATRIX.md                                                                                                                  | Appendix | Active |                               |
| DOC-DATA-288 | guides/data-platform/90_APPENDIX/28_EVOLUTION_PATH_MATRIX.md                                                                                                                     | Appendix | Active |                               |

### Planning

| Doc ID       | Path                                                                                  | Role     | Status     | Notes                                                        |
| ------------ | ------------------------------------------------------------------------------------- | -------- | ---------- | ------------------------------------------------------------ |
| DOC-PLAN-001 | planning/00/01_ECOSYSTEM_PLAN.md                                                      | Plan     | Active     |                                                              |
| DOC-PLAN-002 | planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md                                            | Plan     | Active     |                                                              |
| DOC-PLAN-003 | planning/00/03_CLOSED_LOOP_CHECKLIST.md                                               | Plan     | Active     |                                                              |
| DOC-PLAN-004 | planning/00/04_FULL_PICTURE_PROGRESS.md                                               | Plan     | Active     |                                                              |
| DOC-PLAN-005 | planning/README.md                                                                    | Index    | Active     |                                                              |
| DOC-PLAN-006 | planning/00/05_ECOSYSTEM_PLAN_APPENDIX.md                                             | Appendix | Active     | Ecosystem plan appendix                                      |
| DOC-PLAN-007 | planning/01/01_IR_EXECUTION_PLAN.md                                                   | Plan     | Active     | IR execution plan                                            |
| DOC-PLAN-008 | planning/00/01_ECOSYSTEM_PLAN/01_1_EXECUTIVE_SUMMARY.md                               | Plan     | Active     |                                                              |
| DOC-PLAN-009 | planning/00/01_ECOSYSTEM_PLAN/02_2_GOALS.md                                           | Plan     | Active     |                                                              |
| DOC-PLAN-010 | planning/00/01_ECOSYSTEM_PLAN/03_3_NON_GOALS.md                                       | Plan     | Active     |                                                              |
| DOC-PLAN-011 | planning/00/01_ECOSYSTEM_PLAN/04_4_ALIGNMENT_WITH_FINAL_DESIGN_SSOT.md                | Plan     | Active     |                                                              |
| DOC-PLAN-012 | planning/00/01_ECOSYSTEM_PLAN/05_5_CORE_ARCHITECTURE_OVERVIEW.md                      | Plan     | Active     |                                                              |
| DOC-PLAN-013 | planning/00/01_ECOSYSTEM_PLAN/06_6_CORE_SCOPE_DI_EFFECT_CORE.md                       | Plan     | Active     |                                                              |
| DOC-PLAN-014 | planning/00/01_ECOSYSTEM_PLAN/07_7_CORE_DEPENDENCY_POLICY.md                          | Plan     | Active     |                                                              |
| DOC-PLAN-015 | planning/00/01_ECOSYSTEM_PLAN/08_8_STDLIB_SCOPE_DI_EFFECT_STDLIB.md                   | Plan     | Active     |                                                              |
| DOC-PLAN-016 | planning/00/01_ECOSYSTEM_PLAN/09_9_EXTENSION_PANORAMA_FULL_ECOSYSTEM.md               | Plan     | Active     |                                                              |
| DOC-PLAN-017 | planning/00/01_ECOSYSTEM_PLAN/10_OBSERVABILITY_PACKAGE_DETAIL.md                      | Plan     | Active     |                                                              |
| DOC-PLAN-018 | planning/00/01_ECOSYSTEM_PLAN/11_TESTING_PACKAGE_DETAIL.md                            | Plan     | Active     |                                                              |
| DOC-PLAN-019 | planning/00/01_ECOSYSTEM_PLAN/12_FUNCTIONAL_AND_DATA_PACKAGE_DETAIL.md                | Plan     | Active     |                                                              |
| DOC-PLAN-020 | planning/00/01_ECOSYSTEM_PLAN/13_MONOREPO_LAYOUT.md                                   | Plan     | Active     |                                                              |
| DOC-PLAN-021 | planning/00/01_ECOSYSTEM_PLAN/14_VERSIONING_AND_RELEASE.md                            | Plan     | Active     |                                                              |
| DOC-PLAN-022 | planning/00/01_ECOSYSTEM_PLAN/15_MIGRATION_GUIDANCE.md                                | Plan     | Active     |                                                              |
| DOC-PLAN-023 | planning/00/01_ECOSYSTEM_PLAN/16_RISK_REGISTER.md                                     | Plan     | Active     |                                                              |
| DOC-PLAN-024 | planning/00/01_ECOSYSTEM_PLAN/17_EXPERT_COMMITTEE_REVIEW_SUMMARY.md                   | Plan     | Active     |                                                              |
| DOC-PLAN-025 | planning/00/01_ECOSYSTEM_PLAN/18_MULTI_AGENT_COORDINATION_ROADMAP.md                  | Plan     | Active     |                                                              |
| DOC-PLAN-026 | planning/00/01_ECOSYSTEM_PLAN/19_OPEN_DECISIONS.md                                    | Plan     | Active     |                                                              |
| DOC-PLAN-027 | planning/00/01_ECOSYSTEM_PLAN/20_NEXT_ACTIONS.md                                      | Plan     | Active     |                                                              |
| DOC-PLAN-028 | planning/00/01_ECOSYSTEM_PLAN/21_EXECUTION_ROADMAP_STAGES_0_5.md                      | Plan     | Active     |                                                              |
| DOC-PLAN-029 | planning/01/01_IR_EXECUTION_PLAN/01_1_EXECUTIVE_SUMMARY_AND_GOALS.md                  | Plan     | Active     |                                                              |
| DOC-PLAN-048 | planning/01/01_IR_EXECUTION_PLAN/02_2_STAGE_PLAN_MONTH_1.md                           | Plan     | Active     |                                                              |
| DOC-PLAN-049 | planning/01/01_IR_EXECUTION_PLAN/03_3_STAGE_0_1_IMPLEMENTATION_TASKS_AND_FOOTPRINT.md | Plan     | Active     |                                                              |
| DOC-PLAN-032 | planning/01/01_IR_EXECUTION_PLAN/04_4_CROSS_AGENT_COORDINATION.md                     | Plan     | Active     |                                                              |
| DOC-PLAN-050 | planning/01/01_IR_EXECUTION_PLAN/05_5_STAGE_2_6_DETAILED_PLAN.md                      | Plan     | Active     |                                                              |
| DOC-PLAN-051 | planning/01/01_IR_EXECUTION_PLAN/06_6_STAGE_2_6_EXECUTION_BREAKDOWN.md                | Plan     | Active     |                                                              |
| DOC-PLAN-035 | planning/01/01_IR_EXECUTION_PLAN/07_7_DATA_PLATFORM_SCENARIO_MAPPING.md               | Plan     | Active     |                                                              |
| DOC-PLAN-036 | planning/01/01_IR_EXECUTION_PLAN/08_8_EFFORT_RISK_DECISIONS_AND_REFERENCES.md         | Plan     | Active     |                                                              |
| DOC-PLAN-037 | planning/02/README.md                                                                 | Index    | Active     | Enterprise cutover index                                     |
| DOC-PLAN-038 | planning/02/01_ENTERPRISE_AGENTIC_PLATFORM_CUTOVER_PLAYBOOK.md                        | Plan     | Active     | Docker-first cutover plan                                    |
| DOC-PLAN-039 | planning/02/02_CROSS_DIALOG_CONTINUITY_PROTOCOL.md                                    | Plan     | Active     | Cross-dialog recovery contract                               |
| DOC-PLAN-040 | planning/02/03_EXECUTION_CHECKPOINT_LOG_TEMPLATE.md                                   | Template | Active     | Checkpoint log template                                      |
| DOC-PLAN-041 | planning/00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md                | Plan     | Superseded | Final archived source for legacy planning/02/04 topic        |
| DOC-PLAN-042 | planning/02/05_TOOLCHAIN_INTEGRATION_AND_REPLACEMENT_MATRIX.md                        | Plan     | Active     | Tool ownership and replacement matrix                        |
| DOC-PLAN-043 | planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md                                   | Plan     | Active     | Unattended end-to-end stage roadmap                          |
| DOC-PLAN-052 | planning/00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md                 | Plan     | Superseded | Final archived source for legacy planning/02/07 topic        |
| DOC-PLAN-053 | planning/02/08_AGENTIC_TOOLCHAIN_RUNTIME_STACK.md                                     | Plan     | Active     | Docker-first runtime surface for external agentic tools      |
| DOC-PLAN-044 | planning/02/09_PROVIDER_READINESS_BOUNDARY_PRODUCTIONIZATION_PLAN.md                  | Plan     | Active     | Provider-readiness boundary productionization contract       |
| DOC-PLAN-045 | planning/00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md                 | Plan     | Superseded | Final archived source for legacy planning/02/10 topic        |
| DOC-PLAN-046 | planning/02/11_PROVIDER_AUTHORITY_ACCEPTANCE_GATE_CATALOG.md                          | Plan     | Active     | Unified provider-authority gate catalog and evidence rules   |
| DOC-PLAN-047 | planning/02/12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md                                | Spec     | Active     | Semantic unattended stage orchestration protocol             |
| DOC-PLAN-054 | planning/00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md           | Plan     | Superseded | Final archived source for legacy planning/02/13 topic        |
| DOC-PLAN-055 | planning/02/14_OPENSPEC_INVENTORY_AND_CUTOVER_MATRIX.md                               | Plan     | Active     | OpenSpec inventory baseline and deterministic cutover matrix |
| DOC-PLAN-056 | planning/02/15_OPERATIONAL_CLOSEOUT_PILOT_CHECKLIST_AND_DRY_RUN.md                    | Plan     | Active     | Operational closeout pilot checklist and dry-run protocol    |

---

## Version History

| Version | Date       | Notes                                                                                                                 |
| ------- | ---------- | --------------------------------------------------------------------------------------------------------------------- |
| 5.3     | 2026-03-22 | Register `docs/ssot/dec` decision records and align DEC filenames with SSOT naming policy.                            |
| 5.2     | 2026-03-19 | Remove planning/02 migration-window pointers and finalize archive-only ownership for 04/07/10/13.                     |
| 5.1     | 2026-03-19 | Register planning/00/02_ARCHIVE master execution plan as migration-window source for planning/02/07 pointer.          |
| 5.0     | 2026-03-19 | Register planning/00/02_ARCHIVE migration-window source docs for full-picture, authority-lock, and topology plans.    |
| 4.9     | 2026-03-11 | Register operational closeout pilot checklist and dry-run protocol under planning/02.                                 |
| 4.8     | 2026-03-10 | Register OpenSpec inventory and cutover matrix for canonical path migration batches and execution tracking.           |
| 4.7     | 2026-03-10 | Add information architecture canonicalization plan for OpenSpec/docs cutover and no-legacy-residue execution.         |
| 4.6     | 2026-03-10 | Register agentic toolchain runtime stack and dockerized external tool image contract.                                 |
| 4.5     | 2026-03-10 | Add enterprise agentic master execution plan and register stream-level full-picture execution authority.              |
| 4.4     | 2026-03-08 | Add provider-authority stage implementation plans and gate catalog under planning/02.                                 |
| 4.3     | 2026-03-08 | Add full-picture blueprint, toolchain replacement matrix, and unattended execution full roadmap under planning/02.    |
| 4.2     | 2026-03-08 | Add enterprise cutover planning and cross-dialog continuity protocol templates.                                       |
| 4.1     | 2026-03-01 | Split IR execution plan into section files; register new planning section docs.                                       |
| 4.0     | 2026-02-28 | Split long docs into section files; register new section docs; resolve DOC-GUIDE-039 duplication.                     |
| 3.9     | 2026-02-28 | Register ADR code link registry and dashboard templates guide.                                                        |
| 3.8     | 2026-02-27 | Register IR execution architecture guide.                                                                             |
| 3.7     | 2026-02-26 | Align ADR-037 status with ADR metadata and ADR index.                                                                 |
| 3.6     | 2026-02-26 | Reassign ADR Doc IDs to align ADR-036/ADR-037 numbering.                                                              |
| 3.5     | 2026-02-26 | Register ADR-037 and IR execution plan.                                                                               |
| 3.4     | 2026-02-25 | Register format selection guide.                                                                                      |
| 3.3     | 2026-02-23 | Register historical competing SDD workflow guide (later superseded).                                                  |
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
