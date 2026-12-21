---
subject: di-effect:research:dolphindb-evaluation
role: research
state: experimental
relations:
  part_of: README.md
---

# DolphinDB Evaluation

For the versioned facts on DolphinDB 3.00 and later (releases, clients, images and the adapter
defects found against them), read [DolphinDB Ecosystem on 3.00 and Later](dolphindb-ecosystem.md).

- **Last Updated**: 2026-12-21
- **Status**: Candidate
- **Research class**: vendor and backend evaluation
- **Source corpus**: retired March 2026 `docs/studies/vendors/dolphindb/**`
- **Normative status**: none; this dossier does not approve production adoption.
- **Confidence**: medium

## Question

Should `di-effect` continue evaluating DolphinDB as a specialized time-series and analytics backend
for quant platform workloads?

## Non-Goals

- Do not decide production adoption.
- Do not define a canonical storage architecture.
- Do not bind licensing, vendor support, or operations policy.
- Do not create runbooks before a proofed POC produces execution evidence.

## Evidence Inventory

| Evidence                         | Date       | Class       | Notes                                                                    |
| -------------------------------- | ---------- | ----------- | ------------------------------------------------------------------------ |
| Retired DolphinDB studies corpus | 2026-03    | Fact        | Prior local research under `docs/studies/vendors/dolphindb/**`.          |
| Research-kernel compression pass | 2026-05-14 | Inference   | Historical synthesis of reusable findings, risks, and promotion targets. |
| Future POC evidence pack         | pending    | Requirement | Required before any production or architecture promotion.                |

## Extracted Judgment

**Recommendation**: proceed to a bounded POC, then decide.

The retired corpus gave DolphinDB an 8/10 fit score for quant platform use cases. That score is a
research judgment, not an accepted architecture decision.

## Findings

| Label          | Finding                                                                                                                                                                 | Notes                                                                                      |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| Fact           | The prior corpus identified native time-series orientation, SQL support, streaming support, Python integration, and historical query performance as the main strengths. | These strengths justify a focused backend evaluation.                                      |
| Inference      | DolphinDB is most promising where time-series volume, temporal joins, factor calculation, and backtest data serving dominate the workload.                              | The fit is strongest for specialized analytical paths, not general repository persistence. |
| Inference      | Point-in-time CDC merge, multi-source fusion, HA/DR, and audit/compliance remain lower-confidence areas.                                                                | These need proof before promotion.                                                         |
| Fact           | A target design of 2026-06-08 named DolphinDB the target system of record "after adapter proof" and ClickHouse "contingency only".                                      | The note compared nothing with ClickHouse; the paragraph below says what holds today.      |
| Recommendation | Treat the next step as a POC evidence transition, not a production rollout.                                                                                             | Adoption language must stay out of guides and specs until proof exists.                    |

The design note of 2026-06-08 has left the tree. `quant_platform_target_architecture()` records
DolphinDB as the primary warehouse and compute hub for the service window and DuckLake as the open
lakehouse for exported older history (DR-0060). DR-0061 (2026-12-19) evaluated ClickHouse against the OLAP layer's gates, and DR-0064
(2026-12-20) records the owner's correction of that scope: the question is ClickHouse as the
primary warehouse candidate when DolphinDB is not used, and its essence is the complete optimal
full-replacement stack. DR-0061's facts and DR-0062's loopback measurements stand; no complete
replacement stack is chosen yet, so this open question stays open.

## POC Evidence Pack

A valid POC should produce dated artifacts for:

| Evidence          | Minimum content                                                                  |
| ----------------- | -------------------------------------------------------------------------------- |
| Workload model    | target datasets, cardinality, query classes, ingest rate, retention horizon      |
| Data model        | partitioning strategy, schema versioning, point-in-time semantics, export format |
| Benchmark run     | latency, throughput, concurrency, resource usage, warm/cold behavior             |
| Streaming run     | ingestion stability, windowing or CEP behavior, replay behavior                  |
| Operations drill  | backup/restore, failure recovery, query isolation, capacity alarm                |
| Portability proof | export to open format and fallback read path                                     |
| Cost envelope     | license quote, infrastructure estimate, operational staffing assumption          |

Without these artifacts, the study stays in `Candidate` state.

## Risks

| Risk                   | Impact | Required closure                                      |
| ---------------------- | ------ | ----------------------------------------------------- |
| Operational complexity | high   | operator learning path, runbook draft, recovery drill |
| Ecosystem maturity     | medium | integration test matrix and fallback path             |
| Vendor lock-in         | medium | adapter boundary and open-format export proof         |
| Cost uncertainty       | high   | vendor quote and capacity model                       |
| HA/DR confidence       | medium | failure-mode rehearsal                                |
| Audit/compliance fit   | medium | access, lineage, and evidence retention proof         |

## Promotion Map

| Finding to promote                          | Target surface                                  | Required proof                                                   |
| ------------------------------------------- | ----------------------------------------------- | ---------------------------------------------------------------- |
| DolphinDB is accepted for a live capability | OpenSpec and possibly ADR                       | POC evidence pack, fallback plan, architecture trade-off closure |
| A storage adapter boundary is required      | OpenSpec or ADR                                 | owner subject, package boundary, acceptance tests                |
| Operational procedure is repeatable         | Guide or runbook registry                       | executed drill and maintenance owner                             |
| Benchmark numbers are factual               | Chronicle, report, or `build/evidence` artifact | reproducible run details and dated output                        |
| Vendor facts change                         | this dossier                                    | dated source and impact note                                     |

## Anti-Promotions

Do not promote these claims without new proof:

- "DolphinDB is approved for production."
- "DolphinDB replaces the canonical persistence strategy."
- "The retired POC plan is an executable runbook."
- "The previous fit score is sufficient for adoption."

## Open Questions

1. What exact workloads should the POC represent?
1. Which package or capability subject would own a DolphinDB adapter?
1. What fallback path is acceptable if vendor lock-in or cost fails review?
1. Which HA/DR behavior is required before production can be considered?
1. Which audit and lineage evidence must exist for regulated data flows?

## Review Triggers

- A POC is executed.
- Vendor licensing or supported version facts change.
- A new storage architecture ADR or OpenSpec change is opened.
- Production data platform requirements change enough to invalidate the workload model.
