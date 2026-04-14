"""Tests for internal IO connector operations."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_data.dataeng.io_connectors.api as io_connectors_api
import di_effect_data.dataeng.io_connectors.base as io_connectors_base
import di_effect_data.dataeng.io_connectors.ftp as io_connectors_ftp
from di_effect_adapters.object_store import coerce_object_payload_bytes
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_TABLE_TYPE

# ============================================================================
# Tests
# ============================================================================


def test_resolve_params_and_path_errors():
    with pytest.raises(TypeError):
        io_connectors_base._resolve_params({'key': 1}, 'key')
    with pytest.raises(ValueError):
        io_connectors_base._resolve_path({}, 'missing')


def test_merge_ddb_params_preserves_explicit():
    metadata = {DDB_DATABASE: 'db', DDB_TABLE_TYPE: 'tsdb'}
    params = {DDB_TABLE_TYPE: 'olap'}
    merged = io_connectors_base._merge_ddb_params(metadata, params)
    assert merged[DDB_TABLE_TYPE] == 'olap'
    assert merged[DDB_DATABASE] == 'db'


def test_encode_jsonl_reuses_shared_payload_coercion():
    payload = coerce_object_payload_bytes(memoryview(b'data'))
    assert payload == b'data'

    rows = [{'a': 1}, {'b': 2}]
    encoded = io_connectors_base._encode_jsonl(rows, encoding='utf-8')
    assert encoded.splitlines() == [b'{"a": 1}', b'{"b": 2}']
    assert io_connectors_base._count_rows(rows) == 2
    assert io_connectors_base._count_rows({'a': 1}) is None


def test_normalize_rows_mapping():
    class _Row:
        def __init__(self, payload):
            self._mapping = payload

    rows = io_connectors_base._normalize_rows([_Row({'a': 1}), {'b': 2}, 3])
    assert rows == [{'a': 1}, {'b': 2}, 3]


def test_resolve_ftp_client_happy_path():
    class _StubFTP:
        def __init__(self):
            self.calls = []

        def connect(self, host, port, timeout=None):
            self.calls.append(('connect', host, port, timeout))

        def login(self, user=None, passwd=None):
            self.calls.append(('login', user, passwd))

        def set_pasv(self, passive):
            self.calls.append(('passive', passive))

    ftp, path = io_connectors_ftp._resolve_ftp_client(
        'ftp://user:pass@localhost:2121/path/file.txt',
        params={'passive': True, 'timeout_s': 5},
        ftp_class=_StubFTP,
    )
    assert path == 'path/file.txt'
    assert ('connect', 'localhost', 2121, 5.0) in ftp.calls
    assert ('login', 'user', 'pass') in ftp.calls
    assert ('passive', True) in ftp.calls


def test_resolve_ftp_client_missing_path():
    with pytest.raises(ValueError, match='path'):
        io_connectors_ftp._resolve_ftp_client(
            'ftp://localhost',
            params={},
            ftp_class=object,
        )


def test_read_ftp_object_requires_retrbinary():
    class _NoRetr:
        def connect(self, host, port, timeout=None):
            return None

        def login(self, user=None, passwd=None):
            return None

    with pytest.raises(AttributeError, match='retrbinary'):
        io_connectors_ftp.read_ftp_object('ftp://localhost/file.txt', ftp_class=_NoRetr)


def test_read_api_source_rejects_headers_type():
    with pytest.raises(TypeError):
        io_connectors_api.read_api_source(
            {
                'source.url': 'https://api.example.com',
                'source.params': {'headers': ['bad']},
            }
        )
