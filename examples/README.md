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
