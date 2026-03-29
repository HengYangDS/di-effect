# Closed-Loop Checklist (Ecosystem Completion)

- **Document Series**: 00 Planning (Part 3/4)
- **Previous**: [SSOT Alignment Checklist](eco-002-ssot-alignment-checklist.md)
- **Next**: [Architecture Map and Progress Ledger](eco-004-architecture-map-and-progress-ledger.md)
- **Reading Time**: 15 minutes
- **Last Updated**: 2026-03-01
- **Status**: Active
- **Version**: 1.0
- **Scope**: Closed-loop completion criteria for all packages
- **Owner**: Architecture Committee
- **Reference map**: [Planning Index](../README.md)

## Executive Summary

> **Section Goal**: Define closed-loop completion and show current status.

This checklist formalizes the "closed loop" definition for each package: contract, implementation,
verification, observability, and distribution. It does not redefine responsibilities; see
[Ecosystem Plan (Monorepo + Extensions)](eco-001-ecosystem-plan.md) for scope/tiering and
[SSOT Alignment Checklist](eco-002-ssot-alignment-checklist.md) for SSOT alignment evidence.

Key points:

- All packages meet the baseline closed-loop criteria for their declared scope.
- Boundaries are explicit: adapters are thin, runtimes stay external, and optional deps remain
  opt-in.
- Enhancements listed below are optional expansions, not missing contract obligations.

---

## Closed-Loop Definition

> **Section Goal**: Define the minimal loop elements required for "done".

| Element        | Definition                                           | Evidence                            |
| -------------- | ---------------------------------------------------- | ----------------------------------- |
| Contract       | Public API + boundaries + error policy               | Package README + SSOT docs          |
| Implementation | Behavior matches contract                            | `packages/<pkg>/src`                |
| Verification   | Unit tests + coverage + performance checks (if perf) | `tests/unit`                        |
| Observability  | Errors, hooks, or signals where applicable           | Core hooks + observability adapters |
| Distribution   | Versioned package + optional extras                  | `pyproject.toml`                    |

Baseline evidence applies to all packages unless a boundary is noted in
[Package Closed-Loop Checklist](#package-closed-loop-checklist).

---

## Status Model

> **Section Goal**: Make completion status consistent.

| Status   | Criteria                                         | Action                  |
| -------- | ------------------------------------------------ | ----------------------- |
| Complete | All loop elements present for the declared scope | Maintain + monitor      |
| Partial  | At least one loop element missing                | Fill gap before release |
| Planned  | Scope defined but not implemented                | Build from 00.01 plan   |

---

## Verification Snapshot

> **Section Goal**: Record the current verification footprint.

| Item                                                                | Value                                          | Evidence                                                            |
| ------------------------------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------------- |
| Packages                                                            | 30                                             | `packages/`                                                         |
| Unit test suites                                                    | 30                                             | `tests/unit/di_effect_*`                                            |
| Integration suites                                                  | 5                                              | `tests/integration`                                                 |
| Total tests                                                         | 1436 (1 deselected; zero skips; stubs default) | var/reports/tests logs                                              |
| Coverage                                                            | 96.52% (line)                                  | var/reports/tests logs                                              |
| Matrix                                                              | py36-py313                                     | var/reports/tests/matrix logs                                       |
| Policy gates ([RUN-01](../../guides/reference/runbook-registry.md)) | Pass                                           | var/evidence/run_20260209_daily_snapshot_v6/policy/policy-gates.log |

---

## Package Closed-Loop Checklist

> **Section Goal**: Record closed-loop status per package.

Baseline boundaries (apply to all extension packages unless noted):

- External runtimes are not bundled (adapters only).
- Optional dependencies are opt-in; missing deps degrade gracefully.
- Core never re-exports compat or stdlib symbols.

### Foundation (Compat + Stdlib)

| Package          | Loop Scope         | Status   | Boundary                                             |
| ---------------- | ------------------ | -------- | ---------------------------------------------------- |
| di-effect-compat | Compatibility base | Complete | Backports only; no re-exports                        |
| di-effect-stdlib | Utilities          | Complete | Utilities only; validators in `di-effect-validators` |

### Tier 1 - Core

| Package        | Loop Scope   | Status   | Boundary                                                          |
| -------------- | ------------ | -------- | ----------------------------------------------------------------- |
| di-effect-core | Core runtime | Complete | No stdlib dependency; exporters live in `di-effect-observability` |

### Tier 2 - Domain Extensions

| Package                 | Loop Scope          | Status   | Boundary |
| ----------------------- | ------------------- | -------- | -------- |
| di-effect-fp            | FP adapters         | Complete | -        |
| di-effect-data          | Data pipeline DSL   | Complete | -        |
| di-effect-validators    | Validation adapters | Complete | -        |
| di-effect-perf          | Perf + resilience   | Complete | -        |
| di-effect-async         | Async helpers       | Complete | -        |
| di-effect-test          | Test utilities      | Complete | -        |
| di-effect-cli           | CLI adapters        | Complete | -        |
| di-effect-text          | Text adapters       | Complete | -        |
| di-effect-security      | Security adapters   | Complete | -        |
| di-effect-serialization | Serde adapters      | Complete | -        |
| di-effect-system        | System adapters     | Complete | -        |
| di-effect-collections   | Collection adapters | Complete | -        |

### Tier 3 - Integrations

| Package          | Loop Scope      | Status   | Boundary |
| ---------------- | --------------- | -------- | -------- |
| di-effect-web    | Web adapters    | Complete | -        |
| di-effect-db     | DB adapters     | Complete | -        |
| di-effect-cloud  | Cloud adapters  | Complete | -        |
| di-effect-stream | Stream adapters | Complete | -        |

### Tier 4 - Advanced Extensions

| Package                 | Loop Scope             | Status   | Boundary                                           |
| ----------------------- | ---------------------- | -------- | -------------------------------------------------- |
| di-effect-distributed   | Distributed compute    | Complete | -                                                  |
| di-effect-dataframe     | Dataframe helpers      | Complete | -                                                  |
| di-effect-reactive      | Reactive adapters      | Complete | -                                                  |
| di-effect-observability | Observability adapters | Complete | -                                                  |
| di-effect-events        | Event primitives       | Complete | In-memory store + optional Kafka/Postgres adapters |
| di-effect-saga          | Saga orchestration     | Complete | -                                                  |

### Tier 5 - Enterprise Scenarios

| Package                 | Loop Scope             | Status   | Boundary                                                              |
| ----------------------- | ---------------------- | -------- | --------------------------------------------------------------------- |
| di-effect-orchestration | Orchestration adapters | Complete | -                                                                     |
| di-effect-dataeng       | Data engineering       | Complete | Predicate-based checks with built-in catalog (row_count/schema/drift) |
| di-effect-governance    | Governance primitives  | Complete | Catalog/lineage connectors via optional DataHub/OpenLineage adapters  |
| di-effect-ai            | AI adapters            | Complete | OpenAI adapter limited to chat.completions                            |
| di-effect-api           | API adapters           | Complete | -                                                                     |

---

## Enhancement Backlog (Post-Closure)

> **Section Goal**: Identify optional expansions beyond the closed loop.

1. Expand the quality catalog (null ratio, uniqueness, referential integrity) in
   `di-effect-dataeng`.
1. Expand governance connectors beyond DataHub/OpenLineage when demand justifies it.
1. Expand event adapters beyond Kafka/Postgres when demand justifies it.
1. Expand AI adapters beyond chat completions when demand justifies it.

---

## Next Actions

> **Section Goal**: Keep the checklist current.

- Update this checklist when adding new packages or expanding boundaries.
- Keep [`eco-002-ssot-alignment-checklist.md`](eco-002-ssot-alignment-checklist.md) aligned with delivery status.
- Keep the quant execution roadmap current (Stage 1 priorities: CDC + PIT, data map snapshots,
  monitoring baseline).
- Run the tier dependency gate to enforce SSOT package boundaries.
- Run the internal import gate to keep pyproject dependencies honest.
- Run the BOM gate to prevent encoding drift.
- Run SSOT doc validation (anchors, version history, CJK scan, counts, architecture).
- Use [RUN-01](../../guides/reference/runbook-registry.md) to execute
  the full gate set in one pass.
