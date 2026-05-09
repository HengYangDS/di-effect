"""Tests for pipeline DSL step builders."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

import pytest

from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_adapters.database.sql.keys import SQL_PARAMS
from di_effect_data.metadata.keys.database import DDB_DATABASE
from di_effect_data.metadata.keys.database import DDB_PARAMS
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_URI
from di_effect_data.pipeline.dsl.steps import dolphindb_step
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import sql_step

# ============================================================================
# Test Data
# ============================================================================

SQL_RESOURCE_URI = 'res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1'
DDB_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/orders/derive_orders@v1'

# ============================================================================
# Tests
# ============================================================================


def test_extract_step_accepts_namespaced_source_keys() -> None:
    step_spec = extract_step(
        name='extract_orders',
        source={
            'source.type': 'file',
            'source.path': '/tmp/orders.csv',
            'source.format': 'csv',
            'source.params': {'infer_types': True},
            'source.pk': {'orders': 'order_id'},
        },
        outputs=('orders',),
    )
    assert step_spec.metadata['source.type'] == 'file'
    assert step_spec.metadata['source.path'] == '/tmp/orders.csv'
    assert step_spec.metadata['source.format'] == 'csv'
    assert step_spec.metadata['source.params'] == {'infer_types': True}
    assert step_spec.metadata['source.pk'] == {'orders': 'order_id'}
    assert step_spec.outputs == ('orders',)


@pytest.mark.parametrize(
    'source',
    [
        {'type': 'file'},
        {'path': '/tmp/orders.csv'},
        {'format': 'csv'},
        {'params': {'infer_types': True}},
        {'pk': {'orders': 'order_id'}},
        {'source.type': 's3', 'type': 'file'},
    ],
)
def test_extract_step_rejects_unprefixed_source_keys(source: Dict[str, object]) -> None:
    with pytest.raises(ValueError):
        extract_step(name='extract_orders', source=source)


def test_load_step_accepts_namespaced_sink_keys() -> None:
    step_spec = load_step(
        name='load_orders',
        sink={
            'sink.type': 'duckdb',
            'sink.database': '/data/warehouse.duckdb',
            'sink.table': 'orders',
            'sink.mode': 'append',
            'sink.params': {'database': '/data/warehouse.duckdb'},
        },
        inputs=('orders',),
    )
    assert step_spec.metadata['sink.type'] == 'duckdb'
    assert step_spec.metadata['sink.database'] == '/data/warehouse.duckdb'
    assert step_spec.metadata['sink.table'] == 'orders'
    assert step_spec.metadata['sink.mode'] == 'append'
    assert step_spec.metadata['sink.params'] == {'database': '/data/warehouse.duckdb'}
    assert step_spec.inputs == ('orders',)


@pytest.mark.parametrize(
    'sink',
    [
        {'type': 'duckdb'},
        {'table': 'orders'},
        {'database': '/data/warehouse.duckdb'},
        {'params': {'database': '/data/warehouse.duckdb'}},
        {'sink.type': 'duckdb', 'table': 'orders'},
    ],
)
def test_load_step_rejects_unprefixed_sink_keys(sink: Dict[str, object]) -> None:
    with pytest.raises(ValueError):
        load_step(name='load_orders', sink=sink, inputs=('orders',))


def test_sql_step_populates_metadata_and_keeps_override() -> None:
    step_spec = sql_step(
        name='extract_orders',
        resource_uri=SQL_RESOURCE_URI,
        dialect='postgres',
        outputs=('orders',),
        metadata={SQL_MODE: 'execute'},
    )
    assert step_spec.metadata[RESOURCE_URI] == SQL_RESOURCE_URI
    assert step_spec.metadata[RESOURCE_TYPE] == 'sql'
    assert step_spec.metadata[SQL_DIALECT] == 'postgres'
    assert step_spec.metadata[SQL_MODE] == 'execute'


def test_sql_step_accepts_mode_param() -> None:
    step_spec = sql_step(
        name='merge_orders',
        resource_uri='res://di-effect/examples/sql/postgres/examples/orders/merge_orders@v1',
        dialect='postgres',
        mode='execute',
    )
    assert step_spec.metadata[SQL_MODE] == 'execute'


def test_dolphindb_step_sets_metadata() -> None:
    step_spec = dolphindb_step(
        name='derive_orders',
        resource_uri=DDB_RESOURCE_URI,
        database='dfs://dwd',
        target_table='orders_detail',
        params={'src_table': 'orders'},
    )
    assert step_spec.metadata[RESOURCE_URI] == DDB_RESOURCE_URI
    assert step_spec.metadata[RESOURCE_TYPE] == 'ddb'
    assert step_spec.metadata[DDB_DATABASE] == 'dfs://dwd'
    assert step_spec.metadata[DDB_TARGET_TABLE] == 'orders_detail'
    assert step_spec.metadata[DDB_PARAMS] == {'src_table': 'orders'}


def test_noop_step_returns_none() -> None:
    from di_effect_data.pipeline.dsl.steps import _noop_step

    assert _noop_step() is None


def test_extract_step_rejects_non_mapping() -> None:
    with pytest.raises(TypeError):
        extract_step(name='bad', source=['nope'])  # type: ignore[arg-type]


def test_load_step_rejects_non_mapping() -> None:
    with pytest.raises(TypeError):
        load_step(name='bad', sink=['nope'])  # type: ignore[arg-type]


def test_sql_step_rejects_invalid_params() -> None:
    with pytest.raises(TypeError):
        sql_step(  # type: ignore[arg-type]
            name='bad',
            resource_uri=SQL_RESOURCE_URI,
            dialect='postgres',
            params=['nope'],
        )


def test_sql_step_sets_params_metadata() -> None:
    step_spec = sql_step(
        name='extract_orders',
        resource_uri=SQL_RESOURCE_URI,
        dialect='postgres',
        params={'limit': 10},
    )
    assert step_spec.metadata[SQL_PARAMS] == {'limit': 10}


def test_dolphindb_step_rejects_invalid_params() -> None:
    with pytest.raises(TypeError):
        dolphindb_step(
            name='bad',
            resource_uri=DDB_RESOURCE_URI,
            params=['nope'],  # type: ignore[arg-type]
        )


def test_extract_step_keeps_unknown_keys() -> None:
    step_spec = extract_step(
        name='extract_misc',
        source={'custom.key': 1},
    )
    assert step_spec.metadata['custom.key'] == 1


def test_dolphindb_step_optional_fields_absent() -> None:
    step_spec = dolphindb_step(
        name='derive_orders',
        resource_uri=DDB_RESOURCE_URI,
    )
    assert step_spec.metadata[RESOURCE_URI] == DDB_RESOURCE_URI
    assert step_spec.metadata[RESOURCE_TYPE] == 'ddb'
    assert DDB_DATABASE not in step_spec.metadata
    assert DDB_TARGET_TABLE not in step_spec.metadata
    assert DDB_PARAMS not in step_spec.metadata
