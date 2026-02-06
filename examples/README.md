# Examples

Minimal, SSOT-aligned examples for di-effect.

Examples are user-facing narratives (readability > exhaustiveness).
Verification belongs in `tests/` (assertions + invariants).

## Setup

If you did not install the packages yet, set `PYTHONPATH` to the repo root +
package src paths (or install editable packages). You can also run the modules
via `python -m`.

```
$env:PYTHONPATH="$pwd;packages/di-effect-core/src;packages/di-effect-compat/src;packages/di-effect-stdlib/src;packages/di-effect-fp/src;packages/di-effect-data/src;packages/di-effect-perf/src;packages/di-effect-observability/src;packages/di-effect-test/src;packages/di-effect-orchestration/src"
```

## Core DI

- `basic_di.py`: minimal sync Injector example.
  - Run: `python -m examples.core.basic_di`
- `async_di.py`: AsyncInjector example with concurrent dependency resolution.
  - Run: `python -m examples.core.async_di`

## Data platform (quant scenarios)

Primary quant scenarios live under `examples/data_platform/`:

- `a_share_fundamental_pit_poc.py`: A-share fundamentals (three statements) PIT + factors.
  - Run: `python -m examples.data_platform.scenarios.a_share_fundamental_pit_poc`
- `a_share_minute_poc.py`: A-share minute bars -> features.
  - Run: `python -m examples.data_platform.scenarios.a_share_minute_poc`
- `a_share_tick_snapshot_poc.py`: A-share tick/snapshot microstructure features.
  - Run: `python -m examples.data_platform.scenarios.a_share_tick_snapshot_poc`
- `quant_daily_e2e.py`: A-share daily snapshot -> CDC/PIT -> factor -> CSV E2E.
  - Run: `python -m examples.data_platform.e2e.quant_daily_e2e`
  - Requires integration env + optional deps (see docs/ssot/guides/data-platform).

Assets used by the E2E:
- SQL: `examples/data_platform/sql/a_share_daily.sql`
- DolphinDB script: `examples/data_platform/scripts/quant_factor_daily.dos`

## Data platform (platform primitives)

PoCs + foundations live under `examples/data_platform/`:

- Batch run: `python scripts/run/run_data_platform_examples.py` (add `--include-e2e` to include the E2E flow).

### Ingestion + storage

- `db_object_store_poc.py`: DB <-> object store PoC.
  - Run: `python -m examples.data_platform.ingestion.db_object_store_poc`
- `object_store_ingestion_poc.py`: Object store -> DB ingestion PoC.
  - Run: `python -m examples.data_platform.ingestion.object_store_ingestion_poc`
- `redis_snapshot_poc.py`: Redis snapshot + PIT PoC.
  - Run: `python -m examples.data_platform.ingestion.redis_snapshot_poc`
- `rdbms_poc.py`: RDBMS -> DolphinDB + CSV PoC.
  - Run: `python -m examples.data_platform.ingestion.rdbms_poc`
- `memmap_poc.py`: NumPy memmap -> memmap PoC.
  - Run: `python -m examples.data_platform.ingestion.memmap_poc`
- `dolphindb_to_memmap_poc.py`: DolphinDB -> memmap directory PoC.
  - Run: `python -m examples.data_platform.ingestion.dolphindb_to_memmap_poc`

### CDC + PIT

- `cdc_pit_poc.py`: A-share daily bars CDC -> PIT zipper.
  - Run: `python -m examples.data_platform.cdc.cdc_pit_poc`
- `binlog_cdc_pit_poc.py`: A-share daily bars + fundamentals binlog CDC -> PIT.
  - Run: `python -m examples.data_platform.cdc.binlog_cdc_pit_poc`

### Fusion + fan-out

- `multi_sink_poc.py`: multi-sink fan-out PoC.
  - Run: `python -m examples.data_platform.fusion.multi_sink_poc`
- `multi_source_fusion_poc.py`: A-share daily bars multi-source fusion (RDBMS + CSV).
  - Run: `python -m examples.data_platform.fusion.multi_source_fusion_poc`
- `multi_source_pit_poc.py`: A-share daily bars multi-source -> CDC/PIT zipper.
  - Run: `python -m examples.data_platform.fusion.multi_source_pit_poc`

### Governance + lineage

- `datahub_emit_poc.py`: DataHub catalog emit PoC (A-share).
  - Run: `python -m examples.data_platform.governance.datahub_emit_poc`
- `data_map_quality_lineage_poc.py`: Data map + lineage + quality PoC.
  - Run: `python -m examples.data_platform.governance.data_map_quality_lineage_poc`

### Platform stages

- `stage1_monitoring_poc.py`: Stage 1 monitoring + data map snapshot (A-share).
  - Run: `python -m examples.data_platform.stages.stage1_monitoring_poc`
- `stage2_governance_poc.py`: Stage 2 catalog + lineage (A-share).
  - Run: `python -m examples.data_platform.stages.stage2_governance_poc`
- `stage3_streaming_poc.py`: Stage 3 streaming + PIT parity (A-share ticks).
  - Run: `python -m examples.data_platform.stages.stage3_streaming_poc`
- `stage4_compliance_cost_poc.py`: Stage 4 compliance + cost guardrails (A-share).
  - Run: `python -m examples.data_platform.stages.stage4_compliance_cost_poc`
- `stage5_feature_store_poc.py`: Stage 5 feature store (training + online).
  - Run: `python -m examples.data_platform.stages.stage5_feature_store_poc`

## Orchestration + pipeline

- `orchestration_minimal.py`: A-share pipeline DSL -> orchestration adapter contract.
  - Run: `python -m examples.orchestration.orchestration_minimal`
- `pipeline_mermaid.py`: A-share pipeline -> Mermaid export.
  - Run: `python -m examples.pipeline.pipeline_mermaid`

## IO + connectors

- `dataframe_io_basic.py`: CSV/Parquet/Feather helper demo (A-share data files).
  - Run: `python -m examples.io.dataframe_io_basic`
- `connectors_basic.py`: DB/stream connector helper demo (A-share ticks).
  - Run: `python -m examples.connectors.connectors_basic`

## Web

- `web_service_wsgi.py`: WSGI service + RequestContext binding demo (factor API).
  - Run: `python -m examples.web.web_service_wsgi`
  - Or: `python scripts/run/run_wsgi_service.py`
  - Smoke: `python scripts/run/run_wsgi_service.py --smoke-test`
