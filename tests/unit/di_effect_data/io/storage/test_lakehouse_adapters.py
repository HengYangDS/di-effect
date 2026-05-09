"""Tests for dataframe lakehouse adapters."""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence

import pytest

import di_effect_data.io.storage.delta as delta_module
import di_effect_data.io.storage.filesystem as fsspec_module

# ============================================================================
# Fakes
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
    def __init__(
        self,
        path: str,
        storage_options: Optional[Mapping[str, object]] = None,
        **kwargs: object,
    ) -> None:
        self.path = path
        self.storage_options = storage_options
        self.kwargs = kwargs

    def to_pyarrow_table(self, **kwargs: object) -> object:
        return {'arrow': True, 'kwargs': kwargs}

    def to_pandas(self, **kwargs: object) -> object:
        return {'pandas': True, 'kwargs': kwargs}


class DummyArrowTable:
    def to_pandas(self) -> object:
        return {'pandas': True}


class DummyDeltaWriter:
    def __init__(self) -> None:
        self.calls = []

    def write_deltalake(self, *args: object, **kwargs: object) -> object:
        self.calls.append((args, kwargs))
        return {'ok': True}


class DummyFsspec:
    def __init__(self) -> None:
        self.calls = []

    def filesystem(self, protocol: str, **kwargs: object) -> object:
        self.calls.append(('filesystem', protocol, kwargs))
        return {'fs': protocol}

    def open(self, path: str, mode: str = 'rb', **kwargs: object) -> object:
        self.calls.append(('open', path, mode, kwargs))
        return {'file': path, 'mode': mode}

    def open_files(self, paths: Sequence[str], mode: str = 'rb', **kwargs: object) -> object:
        self.calls.append(('open_files', list(paths), mode, kwargs))
        return {'files': list(paths), 'mode': mode}


# ============================================================================
# Tests
# ============================================================================


def test_load_delta_table_uses_module(monkeypatch: pytest.MonkeyPatch) -> None:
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


def test_delta_table_to_arrow() -> None:
    table = DummyDeltaTable('/tmp/table')
    result = delta_module.delta_table_to_arrow(table, columns=['a'])
    assert result['arrow'] is True
    assert result['kwargs']['columns'] == ['a']


def test_delta_table_to_pandas_prefers_direct_method() -> None:
    table = DummyDeltaTable('/tmp/table')
    result = delta_module.delta_table_to_pandas(table, filters=['x'])
    assert result['pandas'] is True
    assert result['kwargs']['filters'] == ['x']


def test_delta_table_to_pandas_fallbacks_to_arrow() -> None:
    class NoPandasTable:
        def to_pyarrow_table(self, **_kwargs: object) -> object:
            return DummyArrowTable()

    table = NoPandasTable()
    result = delta_module.delta_table_to_pandas(table)
    assert result == {'pandas': True}


def test_write_delta_table_prefers_writer_module(monkeypatch: pytest.MonkeyPatch) -> None:
    writer = DummyDeltaWriter()
    module = type('DummyDeltaModule', (), {'writer': writer})
    monkeypatch.setattr(delta_module, '_DELTALAKE', FakeOptional(True, module))
    result = delta_module.write_delta_table('/tmp/table', {'a': 1}, mode='append')
    assert result == {'ok': True}
    args, kwargs = writer.calls[0]
    assert args[0] == '/tmp/table'
    assert kwargs['mode'] == 'append'


def test_write_delta_table_fallbacks_to_top_level(monkeypatch: pytest.MonkeyPatch) -> None:
    writer = DummyDeltaWriter()
    module = type('DummyDeltaModule', (), {'write_deltalake': writer.write_deltalake})
    monkeypatch.setattr(delta_module, '_DELTALAKE', FakeOptional(True, module))
    result = delta_module.write_delta_table('/tmp/table', {'a': 1})
    assert result == {'ok': True}


def test_fsspec_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    dummy = DummyFsspec()
    monkeypatch.setattr(fsspec_module, '_FSSPEC', FakeOptional(True, dummy))
    fs = fsspec_module.filesystem_for('s3', storage_options={'a': 1}, token='t')
    assert fs['fs'] == 's3'
    file_obj = fsspec_module.open_file('s3://bucket/key', mode='wb')
    assert file_obj['mode'] == 'wb'
    files_obj = fsspec_module.open_files(['a', 'b'])
    assert files_obj['files'] == ['a', 'b']


def test_open_files_requires_paths() -> None:
    with pytest.raises(ValueError):
        fsspec_module.open_files([])
