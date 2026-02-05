"""Tests for data platform IO connectors."""

import tempfile
from pathlib import Path

from di_effect_data.io_runtime import IOManager
from di_effect_dataeng.io_connectors import read_dolphindb_source
from di_effect_dataeng.io_connectors import read_ftp_object
from di_effect_dataeng.io_connectors import read_rdbms_source
from di_effect_dataeng.io_connectors import register_dolphindb_io
from di_effect_dataeng.io_connectors import register_file_io
from di_effect_dataeng.io_connectors import register_object_store_io
from di_effect_dataeng.io_connectors import register_rdbms_io
from di_effect_dataeng.io_connectors import register_redis_snapshot_io


class _FakeBody:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload


class _FakeS3Client:
    def __init__(self, store):
        self.store = store

    def get_object(self, *, Bucket, Key):
        return {'Body': _FakeBody(self.store[(Bucket, Key)])}

    def put_object(self, *, Bucket, Key, Body):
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
            cursor.execute('CREATE TABLE orders (order_id INTEGER, amount REAL)')
            cursor.executemany('INSERT INTO orders VALUES (?, ?)', [(1, 10.0), (2, 12.5)])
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
            cursor.execute('CREATE TABLE orders (order_id INTEGER, amount REAL)')
            cursor.executemany('INSERT INTO orders VALUES (?, ?)', [(1, 10.0), (2, 12.5)])
            conn.commit()
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
        sql_path.write_text('SELECT * FROM orders WHERE order_id > :min_id', encoding='utf-8')

        rows = read_rdbms_source(
            {
                'source.type': 'rdbms',
                'source.params': {'database': str(db_path)},
                'sql.path': str(sql_path),
                'sql.params': {'min_id': 1},
            }
        )
        assert len(rows) == 1
        assert rows[0]['order_id'] == 2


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
        'ddb.script.path': 'ddb/read_orders.dos',
        'ddb.target.table': 'orders',
        'ddb.database': 'dfs://warehouse',
        'ddb.table.type': 'tsdb',
        'ddb.table.partition': {'type': 'hash', 'columns': ['symbol'], 'buckets': 8},
        'ddb.table.options': {'compression': 'lz4'},
        'ddb.plugin.name': 'textdb',
        'ddb.params': {'limit': 10},
    }
    result = read_dolphindb_source(meta, client=client)
    assert result == {'ok': True}
    assert client.calls
    script_path, params = client.calls[0]
    assert script_path == 'ddb/read_orders.dos'
    assert params['limit'] == 10
    assert params['ddb.target.table'] == 'orders'
    assert params['ddb.table.type'] == 'tsdb'
    assert params['ddb.table.partition']['buckets'] == 8
    assert params['ddb.table.options']['compression'] == 'lz4'
    assert params['ddb.plugin.name'] == 'textdb'


def test_read_dolphindb_source_preserves_explicit_params():
    client = _StubDdbClient()
    meta = {
        'ddb.script.path': 'ddb/read_orders.dos',
        'ddb.target.table': 'orders',
        'ddb.database': 'dfs://warehouse',
        'ddb.table.type': 'tsdb',
        'ddb.params': {
            'ddb.target.table': 'orders_override',
            'ddb.table.type': 'olap',
        },
    }
    read_dolphindb_source(meta, client=client)
    assert client.calls
    _, params = client.calls[0]
    assert params['ddb.target.table'] == 'orders_override'
    assert params['ddb.table.type'] == 'olap'
    assert params['ddb.database'] == 'dfs://warehouse'


def test_register_dolphindb_io_merges_table_intent():
    client = _StubDdbClient()
    manager = IOManager()
    register_dolphindb_io(manager, client=client)
    manager.write(
        {
            'sink.type': 'dolphindb',
            'sink.table': 'orders',
            'ddb.script.path': 'ddb/write_orders.dos',
            'ddb.target.table': 'orders',
            'ddb.table.type': 'tsdb',
            'ddb.table.partition': {'type': 'hash', 'columns': ['symbol'], 'buckets': 8},
            'ddb.params': {'mode': 'append'},
        },
        [{'order_id': 1}],
    )
    assert client.calls
    script_path, params = client.calls[0]
    assert script_path == 'ddb/write_orders.dos'
    assert params['mode'] == 'append'
    assert params['ddb.target.table'] == 'orders'
    assert params['ddb.table.type'] == 'tsdb'
