"""Tests for di_effect_data.io_spec helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io_spec.api import api_source
from di_effect_data.io_spec.api import http_source
from di_effect_data.io_spec.dolphindb import dolphindb_sink
from di_effect_data.io_spec.dolphindb import dolphindb_source
from di_effect_data.io_spec.duckdb import duckdb_sink
from di_effect_data.io_spec.duckdb import duckdb_source
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.files import file_source
from di_effect_data.io_spec.object_store import ftp_sink
from di_effect_data.io_spec.object_store import ftp_source
from di_effect_data.io_spec.object_store import oss_source
from di_effect_data.io_spec.object_store import s3_sink
from di_effect_data.io_spec.object_store import s3_source
from di_effect_data.io_spec.rdbms import rdbms_sink
from di_effect_data.io_spec.rdbms import rdbms_source
from di_effect_data.io_spec.redis import redis_source
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import DDB_PLUGIN_NAME
from di_effect_data.metadata_keys import DDB_TABLE_OPTIONS
from di_effect_data.metadata_keys import DDB_TABLE_PARTITION
from di_effect_data.metadata_keys import DDB_TABLE_TYPE
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI

DDB_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/orders/derive_orders@v1'

# ============================================================================
# Tests
# ============================================================================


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
        DDB_TABLE_TYPE: 'tsdb',
        DDB_TABLE_PARTITION: {'type': 'hash', 'columns': ['symbol'], 'buckets': 16},
        DDB_TABLE_OPTIONS: {'compression': 'lz4'},
    }


def test_dolphindb_source_accepts_resource_uri() -> None:
    meta = dolphindb_source(
        resource_uri=DDB_RESOURCE_URI,
        target_table='orders',
        params={'limit': 10},
    )
    assert meta == {
        'type': 'dolphindb',
        RESOURCE_URI: DDB_RESOURCE_URI,
        RESOURCE_TYPE: 'ddb',
        DDB_TARGET_TABLE: 'orders',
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


def test_io_spec_helpers_cover_optional_paths() -> None:
    meta = http_source('https://api.example.com/orders', fmt='TEXT', params={'limit': 5})
    assert meta == {
        'type': 'api',
        'url': 'https://api.example.com/orders',
        'format': 'text',
        'params': {'limit': 5},
    }

    meta = rdbms_source(
        table='orders',
        uri='postgres://user@localhost/db',
        database='analytics',
        params={'ssl': True},
    )
    assert meta['uri'] == 'postgres://user@localhost/db'
    assert meta['params']['database'] == 'analytics'
    assert meta['params']['ssl'] is True

    meta = rdbms_sink(
        table='orders',
        uri='postgres://user@localhost/db',
        mode='overwrite',
        database='analytics',
        params={'ssl': True},
    )
    assert meta['mode'] == 'overwrite'
    assert meta['params']['ssl'] is True

    meta = duckdb_source(table='orders', database='analytics.duckdb', params={'threads': 4})
    assert meta['params']['database'] == 'analytics.duckdb'
    assert meta['params']['threads'] == 4

    meta = duckdb_sink(
        table='orders', database='analytics.duckdb', mode='overwrite', params={'threads': 2}
    )
    assert meta['database'] == 'analytics.duckdb'
    assert meta['params']['threads'] == 2

    meta = dolphindb_sink(
        database='dfs://warehouse',
        table='orders',
        table_type='tsdb',
        table_partition={'type': 'hash', 'columns': ['symbol'], 'buckets': 8},
        table_options={'compression': 'lz4'},
        plugin_name='textdb',
        params={'mode': 'append'},
    )
    assert meta[DDB_PLUGIN_NAME] == 'textdb'
    assert meta['params']['mode'] == 'append'

    meta = dolphindb_source(
        resource_uri=DDB_RESOURCE_URI,
        target_table='orders',
        database='dfs://warehouse',
        params={'limit': 10},
        ddb_params={'schema': 'v1'},
    )
    assert meta[DDB_DATABASE] == 'dfs://warehouse'
    assert meta[DDB_PARAMS]['schema'] == 'v1'


def test_object_spec_helpers_cover_variants() -> None:
    meta = s3_sink('s3://warehouse/orders.json', fmt='JSON', params={'acl': 'private'})
    assert meta['type'] == 's3'
    assert meta['format'] == 'json'
    assert meta['params']['acl'] == 'private'

    meta = oss_source('oss://warehouse/orders.csv', fmt='CSV', params={'encoding': 'utf-8'})
    assert meta['type'] == 'oss'
    assert meta['format'] == 'csv'
    assert meta['params']['encoding'] == 'utf-8'

    meta = ftp_source('ftp://warehouse/orders.csv', fmt='CSV')
    assert meta['type'] == 'ftp'
    assert meta['format'] == 'csv'

    meta = ftp_sink('ftp://warehouse/orders.json', fmt='JSON')
    assert meta['type'] == 'ftp'
    assert meta['format'] == 'json'
