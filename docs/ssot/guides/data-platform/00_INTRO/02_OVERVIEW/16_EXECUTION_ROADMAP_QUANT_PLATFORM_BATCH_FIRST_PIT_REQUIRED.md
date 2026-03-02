# Execution Roadmap - Quant Platform (Batch First, PIT Required)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

> **Goal**: Provide a strict priority plan for minute-frequency quant workloads with PIT as a hard
> constraint.

Key takeaways:

- Batch is the primary lane; streaming is added after PIT/CDC stability.
- CDC + PIT (SCD2/zipper tables) are mandatory when upstream overwrites data.
- Data map and monitoring are Stage 1 items because replay/backfill depends on them.

Primary data path:

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Sources["Sources"] --> Landing["Landing + CDC"] --> PIT["PIT (DolphinDB)"] --> Curated["Curated/Serving"] --> Downstream["Downstream"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Sources,Landing,PIT,Curated,Downstream step
```

Legend: Sources = RDBMS/Redis/Kafka/FTP/S3/OSS/files. Downstream = BI/API/files.

## Stage Priorities

| Stage | Focus                             | Scope (what must exist)                                                                                                                                                                                                                                                                     | Exit Criteria                                                                                                     |
| ----- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| 0     | Batch functional closure          | SQL/script registry + hashes; RDBMS (MySQL primary) + file/FTP/S3/OSS batch reads; Redis batch snapshots; schema checkpoint (minimal); DolphinDB sink; multi-sink fanout; CSV/Parquet/Arrow export; minimal quality checks (row_count/schema/drift)                                         | End-to-end batch ETL runs from source to DolphinDB + file sinks and is reproducible                               |
| 1     | CDC + PIT reliability             | CDC normalization (op/source_ts/source_seq/hash); checkpoints/watermarks; PIT merge (SCD2/zipper); idempotent merges; replay/backfill; multi-source fusion + reconciliation; data map snapshot; monitoring baseline (CDC lag, PIT merge latency, failure rate) with MySQL binlog/redo first | As-of queries correct; overwrite sources retain history; CDC lag within SLA; replay produces consistent PIT state |
| 2     | Governance + consumption baseline | Catalog ingest + lineage export; data map UI/search; BI consumption from curated/serving; data API/sharing surfaces                                                                                                                                                                         | Datasets searchable; lineage visible; BI consumption stable; governance profile enforceable                       |
| 3     | Streaming extension               | Kafka/CDC streaming inputs; micro-batch parity with PIT; exactly-once/at-least-once strategy; streaming observability (watermark/backpressure)                                                                                                                                              | Streaming pipelines converge to the same PIT semantics as batch                                                   |
| 4     | Compliance + cost                 | RBAC/ABAC, redaction, audit retention, cost budgets                                                                                                                                                                                                                                         | Compliance auditable; cost/SLO governance enforced                                                                |
| 5     | Feature store + ML readiness      | Training snapshots + feature engineering; online feature publish; training dataset + labels; feature quality checks; catalog + lineage links                                                                                                                                                | Features published online; training datasets reproducible; quality checks pass                                    |

Notes:

- RDBMS CDC (binlog/redo) is staged into CDC normalize before PIT merge.
- Kafka is treated as a streaming carrier, not the PIT store; PIT remains DolphinDB.
- If business requires historical reconstruction, Stage 1 is non-negotiable.

### Stage Exit Criteria (Quick Scan)

- Stage 0: batch ETL runs end-to-end with reproducible outputs.
- Stage 1: PIT queries correct as-of; CDC lag within SLA; replay/backfill deterministic.
- Stage 2: datasets searchable; lineage visible; BI consumption stable.
- Stage 3: streaming parity with batch PIT; lag and watermark observability in place.
- Stage 4: compliance audits pass; cost guardrails enforced.
- Stage 5: feature store outputs published; training datasets reproducible; quality checks pass.

### Stage Evidence (Examples + Tests)

> **Goal**: Provide concrete proof that each stage has a runnable anchor.

| Stage | Evidence anchor (examples)                                                                                                                                                                                                                                           | Verification                                                                                        |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| 0     | `examples/data_ingestion/rdbms_connector.py`, `examples/data_fusion/multi_sink.py`, `examples/data_ingestion/hybrid_storage.py`, `examples/data_ingestion/object_store.py`, `examples/data_ingestion/redis_snapshot.py`, `examples/data_ingestion/memmap_storage.py` | [RUN-21](../../../reference/05_RUNBOOK_REGISTRY.md)                                                 |
| 1     | `examples/cdc_and_pit/cdc_to_pit.py`, `examples/cdc_and_pit/binlog_realtime.py`, `examples/data_fusion/multi_source_pit.py`, `examples/advanced_production/monitoring.py`                                                                                            | `tests/integration/data_platform/test_data_platform_examples.py` (stage1 + CDC/PIT)                 |
| 2     | `examples/advanced_production/governance.py`                                                                                                                                                                                                                         | `tests/integration/data_platform/test_data_platform_examples.py::test_stage2_governance_example`    |
| 3     | `examples/advanced_production/streaming.py`                                                                                                                                                                                                                          | `tests/integration/data_platform/test_data_platform_examples.py::test_stage3_streaming_example`     |
| 4     | `examples/advanced_production/compliance.py`                                                                                                                                                                                                                         | `tests/integration/data_platform/test_data_platform_examples.py::test_stage4_compliance_example`    |
| 5     | `examples/advanced_production/feature_store.py`                                                                                                                                                                                                                      | `tests/integration/data_platform/test_data_platform_examples.py::test_stage5_feature_store_example` |

Local evidence artifact:
`var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`
