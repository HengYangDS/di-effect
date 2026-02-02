# Examples

Minimal, SSOT-aligned examples for di-effect.

## orchestration_minimal.py

Pipeline DSL -> orchestration adapter contract example.

Run:
- python examples/orchestration_minimal.py

If you did not install the packages yet, set `PYTHONPATH` to the package src
paths first (or install editable packages):
```
$env:PYTHONPATH='packages/di-effect-core/src;packages/di-effect-compat/src;packages/di-effect-stdlib/src;packages/di-effect-fp/src;packages/di-effect-data/src;packages/di-effect-perf/src;packages/di-effect-observability/src;packages/di-effect-test/src;packages/di-effect-orchestration/src'
```

Notes:
- `build_export()` returns a minimal adapter export payload.
- `build_strict_issues()` shows how to validate with strict metadata policy.

Expected shape:
```python
payload = build_export()
assert payload['name'] == 'etl'
assert payload['order'] == ('extract', 'transform')
assert payload['edges'] == (('extract', 'transform'),)
```

## pipeline_mermaid.py

Pipeline DSL -> Mermaid export example.

Run:
- python examples/pipeline_mermaid.py

Expected shape:
```python
diagram = build_mermaid()
assert diagram.splitlines()[0] == 'flowchart TD'
assert 'extract --> transform' in diagram
```

## data_platform_multi_sink_poc.py

Multi-sink fan-out PoC for the data platform DSL.

Run:
- python examples/data_platform_multi_sink_poc.py

Expected shape:
```python
payload = build_multi_sink_payload()
assert payload['name'] == 'orders_multi_sink'
assert ('transform_orders', 'load_csv') in payload['edges']
assert ('transform_orders', 'load_json') in payload['edges']
assert payload['rows_in'] == 2
assert payload['rows_out']['load_csv'] == 2
assert payload['rows_out']['load_json'] == 2
```

## data_platform_db_object_store_poc.py

DB + object store PoC for the data platform DSL (rdbms <-> object store).

Run:
- python examples/data_platform_db_object_store_poc.py

Expected shape:
```python
payload = build_db_object_store_payload()
assert payload['object_to_db']['rows_in'] == 2
assert payload['object_to_db']['rows_out'] == 2
assert payload['db_to_object']['rows_out'] == 2
```

## data_platform_rdbms_poc.py

RDBMS (MySQL-style) -> DolphinDB + CSV PoC for the data platform DSL.

Run:
- python examples/data_platform_rdbms_poc.py

Expected shape:
```python
payload = build_rdbms_payload()
assert payload['name'] == 'orders_rdbms_to_ddb_csv'
assert payload['rows_out']['load_ddb'] == 2
assert payload['rows_out']['load_csv'] == 2
```

## data_platform_multi_source_fusion_poc.py

Multi-source fusion PoC (RDBMS + CSV) with DolphinDB + CSV sinks.

Run:
- python examples/data_platform_multi_source_fusion_poc.py

Expected shape:
```python
payload = build_multi_source_payload()
assert payload['name'] == 'orders_multi_source_fusion'
assert payload['rows_in']['rdbms'] == 2
assert payload['rows_in']['csv'] == 2
assert payload['rows_fused'] == 3
assert payload['rows_out']['load_ddb'] == 3
```

## data_platform_multi_source_pit_poc.py

Multi-source fusion -> CDC/PIT zipper PoC (RDBMS + CSV) with DolphinDB + file sinks.

Run:
- python examples/data_platform_multi_source_pit_poc.py

Expected shape:
```python
payload = build_multi_source_pit_payload()
assert payload['name'] == 'orders_multi_source_pit'
assert payload['rows_in']['rdbms'] == 2
assert payload['rows_in']['csv'] == 2
assert payload['cdc_events'] == 4
assert payload['zipper_rows'] == 4
assert payload['rows_out']['load_zipper'] == 4
```

## data_platform_cdc_pit_poc.py

RDBMS CDC -> PIT zipper PoC for the data platform DSL.

Run:
- python examples/data_platform_cdc_pit_poc.py

Expected shape:
```python
payload = build_cdc_pit_payload()
assert payload['name'] == 'orders_cdc_pit'
assert payload['rows_in'] == 4
assert payload['zipper_rows'] == 4
assert payload['metrics']['ops']['c'] == 2
assert payload['checkpoint']['last_source_seq'] == 4
assert payload['rows_out']['load_zipper'] == 4
assert payload['rows_out']['load_checkpoint'] == 1
assert payload['rows_out']['load_metrics'] == 1
```

## data_platform_binlog_cdc_poc.py

Binlog CDC -> PIT zipper PoC for the data platform DSL.

Run:
- python examples/data_platform_binlog_cdc_poc.py

Expected shape:
```python
payload = build_binlog_cdc_payload()
assert payload['name'] == 'orders_binlog_cdc_pit'
assert payload['rows_in'] == 6
assert payload['zipper_rows']['orders'] == 4
assert payload['zipper_rows']['customers'] == 2
assert payload['rows_out']['load_orders_zipper'] == 4
assert payload['rows_out']['load_customers_zipper'] == 2
assert payload['rows_out']['load_stream_checkpoint'] == 1
assert payload['checkpoint_consistency']['stream_eq_max_table'] is True
```

## dataframe_io_basic.py

Dataframe IO example for CSV/Parquet/Feather helpers.

Run:
- python examples/dataframe_io_basic.py

Expected shape:
```python
payload = build_dataframe_io_demo()
assert payload['csv_read'][0] in ('pandas', 'polars')
assert payload['parquet_write'][0] in ('pandas', 'polars')
assert payload['feather_read'][0] == 'arrow'
```

## connectors_basic.py

DB/stream connector helper example (fake modules).

Run:
- python examples/connectors_basic.py

Expected shape:
```python
payload = build_connector_demo()
assert payload['postgres'][0] == 'postgres'
assert payload['mysql'][0] == 'mysql'
assert payload['mssql'][0] == 'mssql'
assert payload['duckdb'][0] == 'duckdb'
```

## web_service_wsgi.py

Minimal WSGI service that binds RequestContext via di-effect-web and resolves
it through the injector.

Run:
- python examples/web_service_wsgi.py
- python scripts/run_wsgi_service.py

Smoke test:
- python scripts/run_wsgi_service.py --smoke-test

Try:
- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/
