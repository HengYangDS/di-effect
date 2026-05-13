---
Status: stable
Date: 2026-04-14
---

# ADR: Dependency Map - di-effect-core

- **Status**: Active
- **Last Updated**: 2026-05-12
- **Reference map**: [ADR Index](adr-index.md)

---

## Purpose

This map lists ADR-to-ADR references for impact analysis. It is a navigation aid, not a replacement
for SSOT decisions inside each ADR.

---

## Notes

- References are extracted from ADR text by ADR ID mentions.
- A reference is not always a hard dependency; confirm in each ADR's Constraints and Ops Notes.
- This map is updated when ADRs are added, merged, or superseded.

---

## Implementation Gates (post-acceptance)

- ADR-034: determinism tests (spec build/compile) + policy registry
  ([`di_effect_data/pkgdata/policy/registry.toml`][ref-1]) lint passes.
- ADR-035: parity tests (at least one orchestrator) + deterministic export ordering tests + policy
  registry ([`di_effect_data/pkgdata/policy/registry.toml`][ref-2]) lint passes.

---

## Reference Map

By ADR:

| ADR                                    | References (ADR IDs)                                                                     |
| -------------------------------------- | ---------------------------------------------------------------------------------------- |
| adr-001-immutability                   | ADR-008, ADR-009, ADR-012, ADR-013, ADR-016, ADR-023, ADR-029, ADR-032                   |
| ADR-002-EFFECT_FIVE_LAYER              | ADR-001, ADR-003, ADR-004, ADR-005, ADR-009, ADR-011, ADR-013, ADR-022, ADR-023, ADR-027 |
| ADR-003-EFFECT_STANDARDIZATION         | ADR-002, ADR-008, ADR-009, ADR-017, ADR-023, ADR-027                                     |
| ADR-004-DI_RUN_RETURN                  | ADR-002, ADR-007, ADR-008, ADR-009, ADR-011, ADR-023, ADR-028                            |
| ADR-005-SCOPE_ABSTRACTION              | ADR-001, ADR-008, ADR-009, ADR-012, ADR-029, ADR-032                                     |
| ADR-006-CONSTRUCTOR_INJECTION          | ADR-001, ADR-005, ADR-009                                                                |
| ADR-007-EXCEPTIONS_IMPLEMENTATION      | ADR-004, ADR-009, ADR-011, ADR-023, ADR-027, ADR-028                                     |
| ADR-008-BACKPORTS_INTEGRATION          | ADR-009, ADR-025, ADR-032                                                                |
| ADR-009-TYPE_VARIABLE_MANAGEMENT       | ADR-008, ADR-023, ADR-030                                                                |
| ADR-010-ASYNC_PROCESSING               | ADR-008, ADR-009, ADR-012, ADR-013                                                       |
| ADR-011-OBSERVABILITY_STRATEGY         | ADR-009, ADR-015, ADR-026, ADR-027                                                       |
| ADR-012-THREAD_SAFETY                  | ADR-001, ADR-005, ADR-009, ADR-029                                                       |
| ADR-013-PROGRESSIVE_COMPILATION        | ADR-001, ADR-005, ADR-008, ADR-016, ADR-032                                              |
| ADR-014-PARALLEL_RESOLUTION            | ADR-009, ADR-010, ADR-012                                                                |
| ADR-015-OPENTELEMETRY                  | ADR-009, ADR-011, ADR-020, ADR-027                                                       |
| ADR-016-GLOBAL_CACHE                   | ADR-005, ADR-009, ADR-013                                                                |
| ADR-017-HKT_SIMULATION                 | ADR-002, ADR-003, ADR-008, ADR-009, ADR-023                                              |
| ADR-018-GRAPH_PERSISTENCE              | ADR-001, ADR-005, ADR-009, ADR-011, ADR-030                                              |
| ADR-019-VISUALIZATION                  | ADR-008, ADR-011, ADR-018                                                                |
| ADR-020-ENTERPRISE_ARCHITECTURE        | ADR-002, ADR-008, ADR-009, ADR-011, ADR-015, ADR-025, ADR-027, ADR-032                   |
| ADR-021-CONFIG_DSL_SYNTAX_SUGAR        | ADR-002, ADR-007, ADR-008, ADR-011, ADR-017, ADR-022, ADR-026, ADR-028                   |
| ADR-022-OPERATOR_OVERLOADING           | ADR-002, ADR-003, ADR-009, ADR-012, ADR-021, ADR-023                                     |
| ADR-023-RESULT_TYPE_DEFINITION         | ADR-001, ADR-009, ADR-024, ADR-026, ADR-028                                              |
| ADR-024-RESULT_EXTENSIONS              | ADR-009, ADR-023                                                                         |
| ADR-025-OPTIONAL-DEPENDENCIES          | ADR-007, ADR-008, ADR-011, ADR-020, ADR-027, ADR-028, ADR-030, ADR-032                   |
| ADR-026-SERIALIZATION_STRATEGY         | ADR-008, ADR-009, ADR-011, ADR-023, ADR-025, ADR-027                                     |
| ADR-027-HOOK_CONTRACTS                 | ADR-009, ADR-011, ADR-015, ADR-025, ADR-026, ADR-028                                     |
| ADR-028-ERROR_CHANNEL_POLICY           | ADR-004, ADR-007, ADR-008, ADR-009, ADR-021, ADR-023, ADR-025, ADR-026, ADR-027          |
| adr-029-mapbackend-strategy            | ADR-001, ADR-008, ADR-009, ADR-011, ADR-012, ADR-027, ADR-032                            |
| ADR-030-DEPENDENCY_KEY_POLICY          | ADR-001, ADR-005, ADR-007, ADR-009, ADR-018, ADR-028, ADR-031                            |
| ADR-031-FIELD_CAPABILITY_ABSORPTION    | ADR-001, ADR-018, ADR-020, ADR-023, ADR-027, ADR-028, ADR-030                            |
| ADR-032-COMPATIBILITY_BASE_BOUNDARY    | ADR-008, ADR-009, ADR-029                                                                |
| ADR-033-DEPENDENCY_CYCLE_POLICY        | ADR-001, ADR-007, ADR-008, ADR-028, ADR-030                                              |
| ADR-034-PIPELINE_DSL_SPECIFICATION     | ADR-002, ADR-009, ADR-020, ADR-021, ADR-023, ADR-028, ADR-030                            |
| ADR-035-ORCHESTRATION_ADAPTER_CONTRACT | ADR-002, ADR-009, ADR-020, ADR-021, ADR-023, ADR-025, ADR-027, ADR-028, ADR-030, ADR-034 |
| ADR-036-RESOURCE_LIMITS_PLACEMENT      | ADR-011, ADR-020, ADR-025, ADR-027, ADR-028                                              |
| ADR-037-IR_FOUNDATION_AND_AUDIT        | ADR-002, ADR-023, ADR-027, ADR-028, ADR-034, ADR-035                                     |
| ADR-038-REPO_ONTOLOGY_CONTROL_PLANE    | ADR-002, ADR-020                                                                         |
| ADR-039-SUBJECT_TRANSITION_KERNEL      | ADR-002, ADR-038                                                                         |
| ADR-040-PACKAGE_TOPOLOGY               | ADR-020, ADR-039, ADR-041                                                                |
| ADR-041-MECE_PACKAGE_ONTOLOGY          | ADR-020, ADR-038, ADR-039, ADR-040                                                       |

[ref-1]: ../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[ref-2]: ../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
