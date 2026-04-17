"""Tests for data platform IO connectors."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import tempfile
from pathlib import Path
from urllib.error import HTTPError

import pytest

from di_effect_adapters.db.sql_builder import append_where_clause
from di_effect_adapters.db.sql_builder import build_create_table_sql
from di_effect_adapters.db.sql_builder import build_delete_all_sql
from di_effect_adapters.db.sql_builder import build_insert_sql
from di_effect_adapters.db.sql_builder import build_select_literal_sql
from di_effect_adapters.db.sql_builder import build_select_sql
from di_effect_adapters.db.sql_builder import build_where_comparison
from di_effect_data.dataeng.io_connectors.api import read_api_source
from di_effect_data.dataeng.io_connectors.binlog import read_binlog_source
from di_effect_data.dataeng.io_connectors.dolphindb import read_dolphindb_source
from di_effect_data.dataeng.io_connectors.duckdb import read_duckdb_source
from di_effect_data.dataeng.io_connectors.duckdb import write_duckdb_sink
from di_effect_data.dataeng.io_connectors.files import read_file_source
from di_effect_data.dataeng.io_connectors.files import write_file_sink
from di_effect_data.dataeng.io_connectors.ftp import read_ftp_object
from di_effect_data.dataeng.io_connectors.rdbms import read_rdbms_source
from di_effect_data.dataeng.io_connectors.rdbms import write_rdbms_sink
from di_effect_data.dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_data.dataeng.io_connectors.registry import register_file_io
from di_effect_data.dataeng.io_connectors.registry import register_object_store_io
from di_effect_data.dataeng.io_connectors.registry import register_rdbms_io
from di_effect_data.dataeng.io_connectors.registry import register_redis_snapshot_io
from di_effect_data.io_runtime import IOManager
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import DDB_PLUGIN_NAME
from di_effect_data.metadata_keys import DDB_TABLE_OPTIONS
from di_effect_data.metadata_keys import DDB_TABLE_PARTITION
from di_effect_data.metadata_keys import DDB_TABLE_TYPE
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS
from tests._json import write_json_document_file
from tests._json import write_jsonl_documents_file

DDB_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/orders/derive_orders@v1'

# ============================================================================
# Helpers
# ============================================================================


class _FakeBody:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeS3Client:
    def __init__(self, store):
        self.store = store

    def get_object(self, *, Bucket, Key):  # noqa: N803
        return {'Body': _FakeBody(self.store[(Bucket, Key)])}

    def put_object(self, *, Bucket, Key, Body):  # noqa: N803
        self.store[(Bucket, Key)] = Body


class _FakeOssObject:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeOssBucket:
    def __init__(self, store):
        self.store = store

    def get_object(self, key):
        return _FakeOssObject(self.store[key])

    def put_object(self, key, payload):
        self.store[key] = payload


class _FakeFTP:
    store = {}

    def connect(self, host, port, timeout=None):
        self._host = host
        self._port = port
        self._timeout = timeout

    def login(self, user=None, passwd=None):
        self._user = user
        self._passwd = passwd

    def set_pasv(self, passive):
        self._passive = passive

    def retrbinary(self, cmd, callback):
        key = cmd.split(' ', 1)[1]
        callback(self.store[key])

    def storbinary(self, cmd, fileobj):
        key = cmd.split(' ', 1)[1]
        self.store[key] = fileobj.read()

    def quit(self):
        return None


class _StubDdbClient:
    def __init__(self) -> None:
        self.calls = []

    def run_script(self, script_path, params):
        self.calls.append((script_path, dict(params)))
        return {'ok': True}


# ============================================================================
# Tests
# ============================================================================


def test_object_store_io_roundtrip():
    s3_store = {('bucket', 'orders.csv'): b'order_id,amount\n1,10\n'}
    oss_store = {}
    ftp_store = {}
    _FakeFTP.store = ftp_store

    manager = IOManager()
    register_object_store_io(
        manager,
        s3_client=_FakeS3Client(s3_store),
        oss_bucket=_FakeOssBucket(oss_store),
        ftp_class=_FakeFTP,
    )

    payload = manager.read(
        {
            'source.type': 's3',
            'source.uri': 's3://bucket/orders.csv',
            'source.format': 'csv',
            'source.params': {'infer_types': True},
        }
    )
    assert payload[0]['order_id'] == 1

    written = manager.write(
        {
            'sink.type': 'oss',
            'sink.uri': 'oss://warehouse/orders.json',
            'sink.format': 'json',
        },
        b'[]',
    )
    assert written == 2
    assert oss_store['orders.json'] == b'[]'

    ftp_written = manager.write(
        {
            'sink.type': 'ftp',
            'sink.uri': 'ftp://user:pass@localhost/orders.json',
            'sink.format': 'json',
        },
        b'{}',
    )
    assert ftp_written == 2
    assert ftp_store['orders.json'] == b'{}'


def test_read_ftp_object_uses_stub():
    _FakeFTP.store = {'file.txt': b'hello'}
    data = read_ftp_object('ftp://user:pass@localhost/file.txt', ftp_class=_FakeFTP)
    assert data == b'hello'


def test_register_redis_snapshot_io_reads_snapshot():
    class StubRedis:
        def scan(self, cursor=0, match=None, count=1000):
            return 0, [b'key']

        def type(self, key):
            return b'string'

        def get(self, key):
            return b'value'

    manager = IOManager()
    register_redis_snapshot_io(manager, client=StubRedis())
    snapshot = manager.read({'source.type': 'redis'})
    assert snapshot['key']['type'] == 'string'
    assert snapshot['key']['value'] == 'value'


def test_register_rdbms_io_sqlite():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'orders.db'
        import sqlite3

        conn = sqlite3.connect(str(db_path))
        cursor = None
        try:
            cursor = conn.cursor()
            columns = [('order_id', 'INTEGER'), ('amount', 'REAL')]
            cursor.execute(build_create_table_sql('orders', columns))
            cursor.executemany(
                build_insert_sql(
                    'orders',
                    [column for column, _ in columns],
                    placeholder_style='qmark',
                ),
                [(1, 10.0), (2, 12.5)],
            )
            conn.commit()
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()

        manager = IOManager()
        register_rdbms_io(manager)
        rows = manager.read(
            {
                'source.type': 'rdbms',
                'source.table': 'orders',
                'source.params': {'database': str(db_path)},
            }
        )
        assert rows[0]['order_id'] == 1
        written = manager.write(
            {
                'sink.type': 'rdbms',
                'sink.table': 'orders_out',
                'sink.database': str(db_path),
                'sink.mode': 'overwrite',
            },
            [{'order_id': 10, 'amount': 42.0}],
        )
        assert written == 1


def test_read_rdbms_source_sql_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'orders.db'
        sql_path = Path(tmpdir) / 'orders.sql'
        import sqlite3

        conn = sqlite3.connect(str(db_path))
        cursor = None
        try:
            cursor = conn.cursor()
            columns = [('order_id', 'INTEGER'), ('amount', 'REAL')]
            cursor.execute(build_create_table_sql('orders', columns))
            cursor.executemany(
                build_insert_sql(
                    'orders',
                    [column for column, _ in columns],
                    placeholder_style='qmark',
                ),
                [(1, 10.0), (2, 12.5)],
            )
            conn.commit()
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
        sql_path.write_text(
            append_where_clause(
                build_select_sql('orders', ['*']),
                [build_where_comparison('order_id', '>', placeholder=':min_id')],
            ),
            encoding='utf-8',
        )

        rows = read_rdbms_source(
            {
                'source.type': 'rdbms',
                'source.params': {'database': str(db_path)},
                RESOURCE_URI: str(sql_path),
                RESOURCE_TYPE: 'sql',
                SQL_PARAMS: {'min_id': 1},
            }
        )
    assert len(rows) == 1
    assert rows[0]['order_id'] == 2


def test_read_rdbms_source_requires_table_or_sql():
    pattern = re.escape('source.table or {0}'.format(RESOURCE_URI))
    with pytest.raises(ValueError, match=pattern):
        read_rdbms_source({'source.type': 'rdbms', 'source.params': {'database': ':memory:'}})


def test_write_rdbms_sink_rejects_invalid_table():
    with pytest.raises(ValueError, match='sink.table'):
        write_rdbms_sink({'sink.table': 'bad-table'}, [{'order_id': 1}])


def test_write_rdbms_sink_rejects_invalid_columns():
    with pytest.raises(ValueError, match='sink.columns'):
        write_rdbms_sink(
            {
                'sink.table': 'orders',
                'sink.database': ':memory:',
            },
            [{'bad-column': 1}],
        )


def test_register_file_io_csv_roundtrip():
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        source_path = base_dir / 'orders.csv'
        source_path.write_text('order_id,amount\n1,10.5\n', encoding='utf-8')

        manager = IOManager()
        register_file_io(manager)
        rows = manager.read(
            {
                'source.type': 'file',
                'source.path': str(source_path),
                'source.format': 'csv',
                'source.params': {'infer_types': True},
            }
        )
        assert rows[0]['order_id'] == 1
        assert rows[0]['amount'] == 10.5

        sink_path = base_dir / 'orders_out.csv'
        written = manager.write(
            {
                'sink.type': 'file',
                'sink.path': str(sink_path),
                'sink.format': 'csv',
            },
            rows,
        )
        assert written == 1
        assert sink_path.exists()


def test_file_io_csv_escapechar_roundtrip():
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        sink_path = base_dir / 'escaped.csv'
        rows = [{'order_id': 1, 'note': 'hello,world'}]

        manager = IOManager()
        register_file_io(manager)
        manager.write(
            {
                'sink.type': 'file',
                'sink.path': str(sink_path),
                'sink.format': 'csv',
            },
            rows,
        )
        raw = sink_path.read_text(encoding='utf-8')
        assert 'hello\\,world' in raw

        read_rows = manager.read(
            {
                'source.type': 'file',
                'source.path': str(sink_path),
                'source.format': 'csv',
            }
        )
        assert read_rows[0]['note'] == 'hello,world'


def test_register_dolphindb_io_fallback_path():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / 'ddb.json'
        manager = IOManager()
        register_dolphindb_io(manager)
        written = manager.write(
            {
                'sink.type': 'dolphindb',
                'sink.database': 'dfs://warehouse',
                'sink.table': 'orders',
                'sink.path': str(path),
            },
            [{'order_id': 1}],
        )
        assert written == 1
        payload = path.read_text(encoding='utf-8')
        assert '"orders"' in payload


def test_read_dolphindb_source_merges_table_intent():
    client = _StubDdbClient()
    meta = {
        RESOURCE_URI: DDB_RESOURCE_URI,
        RESOURCE_TYPE: 'ddb',
        DDB_TARGET_TABLE: 'orders',
        DDB_DATABASE: 'dfs://warehouse',
        DDB_TABLE_TYPE: 'tsdb',
        DDB_TABLE_PARTITION: {'type': 'hash', 'columns': ['symbol'], 'buckets': 8},
        DDB_TABLE_OPTIONS: {'compression': 'lz4'},
        DDB_PLUGIN_NAME: 'textdb',
        DDB_PARAMS: {'limit': 10},
    }
    result = read_dolphindb_source(meta, client=client)
    assert result == {'ok': True}
    assert client.calls
    script_path, params = client.calls[0]
    assert script_path == DDB_RESOURCE_URI
    assert params['limit'] == 10
    assert params[DDB_TARGET_TABLE] == 'orders'
    assert params[DDB_TABLE_TYPE] == 'tsdb'
    assert params[DDB_TABLE_PARTITION]['buckets'] == 8
    assert params[DDB_TABLE_OPTIONS]['compression'] == 'lz4'
    assert params[DDB_PLUGIN_NAME] == 'textdb'


def test_read_dolphindb_source_preserves_explicit_params():
    client = _StubDdbClient()
    meta = {
        RESOURCE_URI: DDB_RESOURCE_URI,
        RESOURCE_TYPE: 'ddb',
        DDB_TARGET_TABLE: 'orders',
        DDB_DATABASE: 'dfs://warehouse',
        DDB_TABLE_TYPE: 'tsdb',
        DDB_PARAMS: {
            DDB_TARGET_TABLE: 'orders_override',
            DDB_TABLE_TYPE: 'olap',
        },
    }
    read_dolphindb_source(meta, client=client)
    assert client.calls
    _, params = client.calls[0]
    assert params[DDB_TARGET_TABLE] == 'orders_override'
    assert params[DDB_TABLE_TYPE] == 'olap'
    assert params[DDB_DATABASE] == 'dfs://warehouse'


def test_register_dolphindb_io_merges_table_intent():
    client = _StubDdbClient()
    manager = IOManager()
    register_dolphindb_io(manager, client=client)
    manager.write(
        {
            'sink.type': 'dolphindb',
            'sink.table': 'orders',
            RESOURCE_URI: 'res://di-effect/examples/ddb/examples/orders/load_orders@v1',
            RESOURCE_TYPE: 'ddb',
            DDB_TARGET_TABLE: 'orders',
            DDB_TABLE_TYPE: 'tsdb',
            DDB_TABLE_PARTITION: {'type': 'hash', 'columns': ['symbol'], 'buckets': 8},
            DDB_PARAMS: {'mode': 'append'},
        },
        [{'order_id': 1}],
    )
    assert client.calls
    script_path, params = client.calls[0]
    assert script_path == 'res://di-effect/examples/ddb/examples/orders/load_orders@v1'
    assert params['mode'] == 'append'
    assert params[DDB_TARGET_TABLE] == 'orders'
    assert params[DDB_TABLE_TYPE] == 'tsdb'


def test_read_api_source_json_retry_and_query(monkeypatch):
    class _FakeResponse:
        def __init__(self, payload: bytes) -> None:
            self._payload = payload

        def read(self) -> bytes:
            return self._payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class _ApiStub:
        def __init__(self) -> None:
            self.calls = []
            self.attempt = 0

        def __call__(self, request, timeout=None):
            self.calls.append((request, timeout))
            self.attempt += 1
            if self.attempt == 1:
                raise HTTPError(request.full_url, 500, 'boom', {}, None)
            return _FakeResponse(b'{"ok": true}')

    stub = _ApiStub()
    monkeypatch.setattr('di_effect_data.dataeng.io_connectors.api.urlopen', stub)

    meta = {
        'source.url': 'https://api.example.com/orders',
        'source.format': 'json',
        'source.retry.attempts': 2,
        'source.retry.on_status': [500],
        'source.params': {
            'method': 'POST',
            'query': {'limit': 5},
            'json': {'payload': 'ok'},
            'headers': {'X-Trace': '1'},
        },
    }
    payload = read_api_source(meta)
    assert payload == {'ok': True}
    assert len(stub.calls) == 2
    request, timeout = stub.calls[-1]
    assert request.get_method() == 'POST'
    assert 'limit=5' in request.full_url
    headers = {key.lower(): value for key, value in request.headers.items()}
    assert headers['content-type'] == 'application/json'
    assert timeout is None
    assert request.data == json.dumps({'payload': 'ok'}).encode('utf-8')


def test_read_api_source_form_body_and_text(monkeypatch):
    class _FakeResponse:
        def __init__(self, payload: bytes) -> None:
            self._payload = payload

        def read(self) -> bytes:
            return self._payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class _ApiStub:
        def __init__(self) -> None:
            self.calls = []

        def __call__(self, request, timeout=None):
            self.calls.append((request, timeout))
            return _FakeResponse(b'hello')

    stub = _ApiStub()
    monkeypatch.setattr('di_effect_data.dataeng.io_connectors.api.urlopen', stub)

    meta = {
        'source.url': 'https://api.example.com/data',
        'source.format': 'text',
        'source.params': {
            'method': 'PUT',
            'query': 'a=1',
            'body': {'x': 'y'},
        },
    }
    payload = read_api_source(meta)
    assert payload == 'hello'
    request, _ = stub.calls[-1]
    assert request.get_method() == 'PUT'
    assert 'a=1' in request.full_url
    headers = {key.lower(): value for key, value in request.headers.items()}
    assert headers['content-type'] == 'application/x-www-form-urlencoded'
    assert request.data == b'x=y'


def test_read_api_source_rejects_non_http_scheme():
    with pytest.raises(ValueError, match='http or https'):
        read_api_source({'source.url': 'file:///tmp/orders.json', 'source.format': 'json'})


def test_read_file_source_json_jsonl_and_binlog(tmp_path):
    json_path = tmp_path / 'orders.json'
    write_json_document_file(json_path, [{'order_id': 1}, {'order_id': 2}], indent=None)
    json_rows = read_file_source({'source.path': str(json_path), 'source.format': 'json'})
    assert json_rows[0]['order_id'] == 1

    jsonl_path = tmp_path / 'orders.jsonl'
    write_jsonl_documents_file(jsonl_path, [{'order_id': 1}, {'order_id': 2}])
    jsonl_rows = read_file_source({'source.path': str(jsonl_path), 'source.format': 'jsonl'})
    assert len(jsonl_rows) == 2
    assert jsonl_rows[1]['order_id'] == 2

    binlog_rows = read_file_source(
        {'source.path': str(jsonl_path), 'source.format': 'binlog-jsonl'}
    )
    assert len(binlog_rows) == 2

    with pytest.raises(ValueError):
        read_file_source({'source.path': str(json_path), 'source.format': 'yaml'})


def test_write_file_sink_bytes_and_jsonl(tmp_path):
    raw_path = tmp_path / 'payload.bin'
    written = write_file_sink(
        {
            'sink.path': str(raw_path),
            'sink.format': 'json',
        },
        b'bytes',
    )
    assert written == 5
    assert raw_path.read_bytes() == b'bytes'

    jsonl_path = tmp_path / 'orders.jsonl'
    rows = [{'order_id': 1}, {'order_id': 2}]
    written = write_file_sink(
        {
            'sink.path': str(jsonl_path),
            'sink.format': 'jsonl',
        },
        rows,
    )
    assert written == 2
    assert len(jsonl_path.read_text(encoding='utf-8').splitlines()) == 2

    with pytest.raises(ValueError):
        write_file_sink(
            {
                'sink.path': str(jsonl_path),
                'sink.format': 'jsonl',
            },
            [1, 2],
        )


def test_read_binlog_source_basic(tmp_path):
    binlog_path = tmp_path / 'binlog.jsonl'
    event = {
        'event': 'write_rows',
        'table': 'orders',
        'source_ts': '2026-01-01T00:00:00',
        'rows': [{'after': {'order_id': 1, 'amount': 10.0}}],
        'binlog_file': 'mysql-bin.000001',
        'log_pos': 100,
    }
    write_jsonl_documents_file(binlog_path, [event])
    events = read_binlog_source(
        {
            'source.path': str(binlog_path),
            'source.format': 'jsonl',
            'source.pk': 'order_id',
        }
    )
    assert len(events) == 1
    assert events[0]['pk'] == '1'
    assert events[0]['op'] == 'c'
    assert events[0]['payload']['order_id'] == 1
    assert 'after' not in events[0]
    assert 'before' not in events[0]


def test_read_rdbms_source_uses_fetch_sql():
    class _Row:
        def __init__(self, payload):
            self._mapping = payload

    class _Executor:
        def __init__(self):
            self.calls = []

        def fetch_sql(self, sql, params):
            self.calls.append((sql, dict(params)))
            return [_Row({'order_id': 1})]

    executor = _Executor()
    rows = read_rdbms_source(
        {
            'source.type': 'rdbms',
            'source.table': 'orders',
        },
        executor=executor,
    )
    assert rows == [{'order_id': 1}]
    assert executor.calls[0][0] == build_select_sql('orders', ['*'], quote_identifiers=True)


def test_read_rdbms_source_uses_execute_sql():
    class _Executor:
        def __init__(self):
            self.calls = []

        def execute_sql(self, sql, params):
            self.calls.append((sql, dict(params)))
            return [{'order_id': 2}]

    executor = _Executor()
    rows = read_rdbms_source(
        {
            'source.type': 'rdbms',
            'source.table': 'orders',
        },
        executor=executor,
    )
    assert rows == [{'order_id': 2}]


def test_read_rdbms_source_with_resource_uri_executor(tmp_path):
    sql_path = tmp_path / 'orders.sql'
    sql_path.write_text(build_select_literal_sql('1', alias='order_id'), encoding='utf-8')

    class _Executor:
        def __init__(self):
            self.calls = []

        def execute_path(self, path, params):
            self.calls.append((path, dict(params)))
            return 1

        def fetch_path(self, path, params):
            self.calls.append((path, dict(params)))
            return [{'order_id': 1}]

    executor = _Executor()
    result = read_rdbms_source(
        {
            'source.type': 'rdbms',
            RESOURCE_URI: str(sql_path),
            RESOURCE_TYPE: 'sql',
            SQL_MODE: 'execute',
        },
        executor=executor,
    )
    assert result == 1
    assert executor.calls


def test_write_rdbms_sink_executor_inserts_rows():
    class _Executor:
        def __init__(self):
            self.calls = []

        def execute_sql(self, sql, params=None):
            self.calls.append((sql, params))

    executor = _Executor()
    rows = [{'order_id': 1, 'amount': 10.0}]
    written = write_rdbms_sink(
        {
            'sink.type': 'rdbms',
            'sink.table': 'orders',
            'sink.mode': 'overwrite',
        },
        rows,
        executor=executor,
    )
    assert written == 1
    expected_delete = build_delete_all_sql('orders', quote_identifiers=True)
    expected_insert = build_insert_sql(
        'orders',
        list(rows[0]),
        placeholder_style='named',
        quote_identifiers=True,
    )
    assert any(call[0] == expected_delete for call in executor.calls)
    assert any(call[0] == expected_insert for call in executor.calls)


def test_duckdb_roundtrip_with_sqlite_stub(tmp_path, monkeypatch):
    import sqlite3

    def _fake_duckdb_connection(path, module=None, **_kwargs):
        return sqlite3.connect(path, isolation_level=None)

    monkeypatch.setattr(
        'di_effect_data.dataeng.io_connectors.duckdb.create_duckdb_connection',
        _fake_duckdb_connection,
    )
    db_path = tmp_path / 'duck.db'
    rows = [{'order_id': 1, 'amount': 10.0}, {'order_id': 2, 'amount': 12.5}]

    written = write_duckdb_sink(
        {
            'sink.type': 'duckdb',
            'sink.table': 'orders',
            'sink.database': str(db_path),
            'sink.mode': 'overwrite',
        },
        rows,
    )
    assert written == 2

    result = read_duckdb_source(
        {
            'source.type': 'duckdb',
            'source.table': 'orders',
            'source.params': {'database': str(db_path)},
        }
    )
    assert result[0]['order_id'] == 1


def test_read_duckdb_source_requires_table_or_sql():
    pattern = re.escape('source.table or {0}'.format(RESOURCE_URI))
    with pytest.raises(ValueError, match=pattern):
        read_duckdb_source({'source.type': 'duckdb', 'source.params': {'database': ':memory:'}})


def test_write_duckdb_sink_rejects_invalid_table():
    with pytest.raises(ValueError, match='sink.table'):
        write_duckdb_sink({'sink.table': 'bad-table'}, [{'order_id': 1}])


def test_write_duckdb_sink_rejects_invalid_columns():
    with pytest.raises(ValueError, match='sink.columns'):
        write_duckdb_sink(
            {
                'sink.table': 'orders',
                'sink.database': ':memory:',
            },
            [{'bad-column': 1}],
        )


def test_register_object_store_io_jsonl_roundtrip():
    s3_store = {('bucket', 'orders.jsonl'): b'{"order_id": 1}\n{"order_id": 2}\n'}
    manager = IOManager()
    register_object_store_io(
        manager,
        s3_client=_FakeS3Client(s3_store),
    )
    rows = manager.read(
        {
            'source.type': 's3',
            'source.uri': 's3://bucket/orders.jsonl',
            'source.format': 'jsonl',
        }
    )
    assert rows[1]['order_id'] == 2

    written = manager.write(
        {
            'sink.type': 's3',
            'sink.uri': 's3://bucket/orders_out.jsonl',
            'sink.format': 'jsonl',
        },
        rows,
    )
    assert written == 2
    assert ('bucket', 'orders_out.jsonl') in s3_store
    payload = s3_store[('bucket', 'orders_out.jsonl')]
    assert payload.count(b'\n') == 1


def test_read_ftp_object_rejects_non_ftp():
    with pytest.raises(ValueError, match='ftp uri must start with ftp://'):
        read_ftp_object('http://example.com/file.txt', ftp_class=_FakeFTP)
