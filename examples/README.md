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

## Data platform (quant scenarios)

Primary quant scenarios live under `examples/data_platform/`:

- `a_share_fundamental_pit_poc.py`: A-share fundamentals (three statements) PIT + factors.
  - Run: `python -m examples.data_platform.a_share_fundamental_pit_poc`
- `a_share_minute_poc.py`: A-share minute bars -> features.
  - Run: `python -m examples.data_platform.a_share_minute_poc`
- `a_share_tick_snapshot_poc.py`: A-share tick/snapshot microstructure features.
  - Run: `python -m examples.data_platform.a_share_tick_snapshot_poc`
- `quant_daily_e2e.py`: A-share daily snapshot -> CDC/PIT -> factor -> CSV E2E.
  - Run: `python -m examples.data_platform.quant_daily_e2e`
  - Requires integration env + optional deps (see docs/ssot/guides/data-platform).

Assets used by the E2E:
- SQL: `examples/data_platform/sql/a_share_daily.sql`
- DolphinDB script: `examples/data_platform/scripts/quant_factor_daily.dos`

## Data platform (platform primitives)

PoCs + foundations live under `examples/data_platform/`:

- Batch run: `python scripts/run_data_platform_examples.py` (add `--include-e2e` to include the E2E flow).

- `multi_sink_poc.py`: multi-sink fan-out PoC.
  - Run: `python -m examples.data_platform.multi_sink_poc`
- `db_object_store_poc.py`: DB <-> object store PoC.
  - Run: `python -m examples.data_platform.db_object_store_poc`
- `rdbms_poc.py`: RDBMS -> DolphinDB + CSV PoC.
  - Run: `python -m examples.data_platform.rdbms_poc`
- `memmap_poc.py`: NumPy memmap -> memmap PoC.
  - Run: `python -m examples.data_platform.memmap_poc`
- `multi_source_fusion_poc.py`: A-share daily bars multi-source fusion (RDBMS + CSV).
  - Run: `python -m examples.data_platform.multi_source_fusion_poc`
- `multi_source_pit_poc.py`: A-share daily bars multi-source -> CDC/PIT zipper.
  - Run: `python -m examples.data_platform.multi_source_pit_poc`
- `cdc_pit_poc.py`: A-share daily bars CDC -> PIT zipper.
  - Run: `python -m examples.data_platform.cdc_pit_poc`
- `binlog_cdc_pit_poc.py`: A-share daily bars + fundamentals binlog CDC -> PIT.
  - Run: `python -m examples.data_platform.binlog_cdc_pit_poc`
- `stage1_monitoring_poc.py`: Stage 1 monitoring + data map snapshot (A-share).
  - Run: `python -m examples.data_platform.stage1_monitoring_poc`
- `stage2_governance_poc.py`: Stage 2 catalog + lineage (A-share).
  - Run: `python -m examples.data_platform.stage2_governance_poc`
- `stage3_streaming_poc.py`: Stage 3 streaming + PIT parity (A-share ticks).
  - Run: `python -m examples.data_platform.stage3_streaming_poc`
- `stage4_compliance_cost_poc.py`: Stage 4 compliance + cost guardrails (A-share).
  - Run: `python -m examples.data_platform.stage4_compliance_cost_poc`

## Orchestration + pipeline

- `orchestration_minimal.py`: A-share pipeline DSL -> orchestration adapter contract.
  - Run: `python examples/orchestration_minimal.py`
- `pipeline_mermaid.py`: A-share pipeline -> Mermaid export.
  - Run: `python examples/pipeline_mermaid.py`

## IO + connectors

- `dataframe_io_basic.py`: CSV/Parquet/Feather helper demo (A-share data files).
  - Run: `python examples/dataframe_io_basic.py`
- `connectors_basic.py`: DB/stream connector helper demo (A-share ticks).
  - Run: `python examples/connectors_basic.py`

## Web

- `web_service_wsgi.py`: WSGI service + RequestContext binding demo (factor API).
  - Run: `python examples/web_service_wsgi.py`
  - Or: `python scripts/run_wsgi_service.py`
  - Smoke: `python scripts/run_wsgi_service.py --smoke-test`
