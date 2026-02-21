"""Tests for dataframe lakehouse adapters."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence

import pytest

import di_effect_dataframe.delta as delta_module
import di_effect_dataframe.fsspec as fsspec_module
import di_effect_dataframe.iceberg as iceberg_module

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available: bool, module: Optional[object] = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: str = '') -> object:
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


class DummyDeltaTable:
    def __init__(self, path: str, storage_options: Optional[Mapping[str, object]] = None, **kwargs):
        self.path = path
        self.storage_options = storage_options
        self.kwargs = kwargs

    def to_pyarrow_table(self, **kwargs) -> object:
        return {'arrow': True, 'kwargs': kwargs}

    def to_pandas(self, **kwargs) -> object:
        return {'pandas': True, 'kwargs': kwargs}


class DummyArrowTable:
    def to_pandas(self) -> object:
        return {'pandas': True}


class DummyDeltaWriter:
    def __init__(self) -> None:
        self.calls = []

    def write_deltalake(self, *args: Any, **kwargs: Any) -> object:
        self.calls.append((args, kwargs))
        return {'ok': True}


class DummyCatalog:
    def __init__(self) -> None:
        self.calls = []

    def load_table(self, identifier: Any) -> object:
        self.calls.append(identifier)
        return {'table': identifier}


class DummyCatalogModule:
    def __init__(self) -> None:
        self.calls = []

    def load_catalog(self, name: str, **kwargs: Any) -> DummyCatalog:
        self.calls.append((name, kwargs))
        return DummyCatalog()


class DummyStaticTable:
    def __init__(self) -> None:
        self.calls = []

    @classmethod
    def from_metadata(cls, path: str) -> object:
        return {'metadata': path}


class DummyTableModule:
    StaticTable = DummyStaticTable


class DummyTable:
    def __init__(self) -> None:
        self.calls = []

    def scan(self, **kwargs: Any) -> object:
        self.calls.append(kwargs)
        return DummyScan()


class DummyScan:
    def to_arrow(self) -> object:
        return {'arrow': True}

    def to_pandas(self) -> object:
        return {'pandas': True}


class DummyFsspec:
    def __init__(self) -> None:
        self.calls = []

    def filesystem(self, protocol: str, **kwargs: Any) -> object:
        self.calls.append(('filesystem', protocol, kwargs))
        return {'fs': protocol}

    def open(self, path: str, mode: str = 'rb', **kwargs: Any) -> object:
        self.calls.append(('open', path, mode, kwargs))
        return {'file': path, 'mode': mode}

    def open_files(self, paths: Sequence[str], mode: str = 'rb', **kwargs: Any) -> object:
        self.calls.append(('open_files', list(paths), mode, kwargs))
        return {'files': list(paths), 'mode': mode}


# ============================================================================
# Tests
# ============================================================================


def test_load_delta_table_uses_module(monkeypatch):
    module = type('DummyDeltaModule', (), {'DeltaTable': DummyDeltaTable})
    monkeypatch.setattr(delta_module, '_DELTALAKE', FakeOptional(True, module))
    table = delta_module.load_delta_table(
        ' /tmp/table ',
        storage_options={'a': 1},
        version=2,
    )
    assert isinstance(table, DummyDeltaTable)
    assert table.path == '/tmp/table'
    assert table.storage_options == {'a': 1}
    assert table.kwargs['version'] == 2


def test_delta_table_to_arrow():
    table = DummyDeltaTable('/tmp/table')
    result = delta_module.delta_table_to_arrow(table, columns=['a'])
    assert result['arrow'] is True
    assert result['kwargs']['columns'] == ['a']


def test_delta_table_to_pandas_prefers_direct_method():
    table = DummyDeltaTable('/tmp/table')
    result = delta_module.delta_table_to_pandas(table, filters=['x'])
    assert result['pandas'] is True
    assert result['kwargs']['filters'] == ['x']


def test_delta_table_to_pandas_fallbacks_to_arrow():
    class NoPandasTable:
        def to_pyarrow_table(self, **_kwargs) -> object:
            return DummyArrowTable()

    table = NoPandasTable()
    result = delta_module.delta_table_to_pandas(table)
    assert result == {'pandas': True}


def test_write_delta_table_prefers_writer_module(monkeypatch):
    writer = DummyDeltaWriter()
    module = type('DummyDeltaModule', (), {'writer': writer})
    monkeypatch.setattr(delta_module, '_DELTALAKE', FakeOptional(True, module))
    result = delta_module.write_delta_table('/tmp/table', {'a': 1}, mode='append')
    assert result == {'ok': True}
    args, kwargs = writer.calls[0]
    assert args[0] == '/tmp/table'
    assert kwargs['mode'] == 'append'


def test_write_delta_table_fallbacks_to_top_level(monkeypatch):
    writer = DummyDeltaWriter()
    module = type('DummyDeltaModule', (), {'write_deltalake': writer.write_deltalake})
    monkeypatch.setattr(delta_module, '_DELTALAKE', FakeOptional(True, module))
    result = delta_module.write_delta_table('/tmp/table', {'a': 1})
    assert result == {'ok': True}


def test_load_iceberg_catalog(monkeypatch):
    catalog_module = DummyCatalogModule()
    module = type('DummyPyIceberg', (), {'catalog': catalog_module})
    monkeypatch.setattr(iceberg_module, '_PYICEBERG', FakeOptional(True, module))
    catalog = iceberg_module.load_iceberg_catalog('demo', config={'a': 1})
    assert isinstance(catalog, DummyCatalog)
    assert catalog_module.calls[0][0] == 'demo'
    assert catalog_module.calls[0][1]['a'] == 1


def test_load_iceberg_table(monkeypatch):
    catalog_module = DummyCatalogModule()
    module = type('DummyPyIceberg', (), {'catalog': catalog_module})
    monkeypatch.setattr(iceberg_module, '_PYICEBERG', FakeOptional(True, module))
    table = iceberg_module.load_iceberg_table('db.table')
    assert table['table'] == 'db.table'


def test_load_iceberg_table_from_metadata(monkeypatch):
    module = type('DummyPyIceberg', (), {'table': DummyTableModule})
    monkeypatch.setattr(iceberg_module, '_PYICEBERG', FakeOptional(True, module))
    table = iceberg_module.load_iceberg_table_from_metadata('/tmp/meta.json')
    assert table['metadata'] == '/tmp/meta.json'


def test_scan_iceberg_table():
    table = DummyTable()
    scan = iceberg_module.scan_iceberg_table(
        table,
        row_filter='x > 1',
        selected_fields=['a', 'b'],
        limit=10,
    )
    assert isinstance(scan, DummyScan)
    assert table.calls[0]['row_filter'] == 'x > 1'
    assert table.calls[0]['selected_fields'] == ['a', 'b']
    assert table.calls[0]['limit'] == 10


def test_iceberg_scan_to_arrow_and_pandas():
    scan = DummyScan()
    assert iceberg_module.iceberg_scan_to_arrow(scan) == {'arrow': True}
    assert iceberg_module.iceberg_scan_to_pandas(scan) == {'pandas': True}


def test_fsspec_helpers(monkeypatch):
    dummy = DummyFsspec()
    monkeypatch.setattr(fsspec_module, '_FSSPEC', FakeOptional(True, dummy))
    fs = fsspec_module.filesystem_for('s3', storage_options={'a': 1}, token='t')
    assert fs['fs'] == 's3'
    file_obj = fsspec_module.open_file('s3://bucket/key', mode='wb')
    assert file_obj['mode'] == 'wb'
    files_obj = fsspec_module.open_files(['a', 'b'])
    assert files_obj['files'] == ['a', 'b']


def test_open_files_requires_paths():
    with pytest.raises(ValueError):
        fsspec_module.open_files([])
