from di_effect_data.io_spec import api_source
from di_effect_data.io_spec import dolphindb_sink
from di_effect_data.io_spec import dolphindb_source
from di_effect_data.io_spec import duckdb_source
from di_effect_data.io_spec import duckdb_sink
from di_effect_data.io_spec import file_sink
from di_effect_data.io_spec import file_source
from di_effect_data.io_spec import rdbms_sink
from di_effect_data.io_spec import rdbms_source
from di_effect_data.io_spec import redis_source
from di_effect_data.io_spec import s3_source


def test_file_source_normalizes_format_and_params() -> None:
    meta = file_source(
        path='/tmp/orders.csv',
        fmt='CSV',
        params={'infer_types': True},
    )
    assert meta == {
        'type': 'file',
        'path': '/tmp/orders.csv',
        'format': 'csv',
        'params': {'infer_types': True},
    }


def test_file_sink_omits_params_when_empty() -> None:
    meta = file_sink(path='/tmp/orders_out.csv', fmt='csv')
    assert meta == {
        'type': 'file',
        'path': '/tmp/orders_out.csv',
        'format': 'csv',
    }


def test_rdbms_source_with_table_and_database() -> None:
    meta = rdbms_source(table='orders', database='orders.db')
    assert meta == {
        'type': 'rdbms',
        'table': 'orders',
        'params': {'database': 'orders.db'},
    }


def test_rdbms_sink_with_mode_and_uri() -> None:
    meta = rdbms_sink(
        table='orders',
        uri='mysql://user@localhost/db',
        mode='append',
        database='orders.db',
    )
    assert meta == {
        'type': 'rdbms',
        'table': 'orders',
        'uri': 'mysql://user@localhost/db',
        'mode': 'append',
        'params': {'database': 'orders.db'},
    }


def test_dolphindb_sink_allows_optional_path() -> None:
    meta = dolphindb_sink(
        database='dfs://warehouse',
        table='orders',
        path='/tmp/orders.json',
        mode='defer',
        table_type='tsdb',
        table_partition={'type': 'hash', 'columns': ['symbol'], 'buckets': 16},
        table_options={'compression': 'lz4'},
    )
    assert meta == {
        'type': 'dolphindb',
        'database': 'dfs://warehouse',
        'table': 'orders',
        'path': '/tmp/orders.json',
        'mode': 'defer',
        'ddb.table.type': 'tsdb',
        'ddb.table.partition': {'type': 'hash', 'columns': ['symbol'], 'buckets': 16},
        'ddb.table.options': {'compression': 'lz4'},
    }


def test_dolphindb_source_accepts_script_path() -> None:
    meta = dolphindb_source(
        script_path='ddb/read_orders.dos',
        target_table='orders',
        params={'limit': 10},
    )
    assert meta == {
        'type': 'dolphindb',
        'ddb.script.path': 'ddb/read_orders.dos',
        'ddb.target.table': 'orders',
        'params': {'limit': 10},
    }


def test_redis_source_merges_optional_params() -> None:
    meta = redis_source(
        'redis://localhost:6379/0',
        match='orders:*',
        decode=False,
        count=50,
        params={'db': 0},
    )
    assert meta == {
        'type': 'redis',
        'uri': 'redis://localhost:6379/0',
        'params': {'db': 0, 'match': 'orders:*', 'decode': False, 'count': 50},
    }


def test_s3_source_normalizes_format() -> None:
    meta = s3_source('s3://warehouse/orders.parquet', fmt='PARQUET')
    assert meta == {
        'type': 's3',
        'uri': 's3://warehouse/orders.parquet',
        'format': 'parquet',
    }


def test_duckdb_sink_sets_database() -> None:
    meta = duckdb_sink(table='orders', database='analytics.duckdb', mode='append')
    assert meta == {
        'type': 'duckdb',
        'table': 'orders',
        'database': 'analytics.duckdb',
        'mode': 'append',
    }


def test_duckdb_source_with_table_and_database() -> None:
    meta = duckdb_source(table='orders', database='analytics.duckdb')
    assert meta == {
        'type': 'duckdb',
        'table': 'orders',
        'params': {'database': 'analytics.duckdb'},
    }


def test_api_source_sets_url() -> None:
    meta = api_source('https://api.example.com/orders', fmt='json', params={'limit': 10})
    assert meta == {
        'type': 'api',
        'url': 'https://api.example.com/orders',
        'format': 'json',
        'params': {'limit': 10},
    }
