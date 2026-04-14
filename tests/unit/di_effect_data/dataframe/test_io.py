"""Tests for dataframe IO helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_data.dataframe.io as io_module
from di_effect_data.dataframe.frames import create_polars_frame
from di_effect_data.dataframe.io import create_pandas_frame
from di_effect_data.dataframe.io import read_csv
from di_effect_data.dataframe.io import read_feather
from di_effect_data.dataframe.io import read_parquet
from di_effect_data.dataframe.io import write_csv
from di_effect_data.dataframe.io import write_feather
from di_effect_data.dataframe.io import write_parquet

# ============================================================================
# Tests
# ============================================================================


def test_create_pandas_frame_uses_dataframe_class():
    class FakeFrame:
        def __init__(self, data, **kwargs):
            self.data = data
            self.kwargs = kwargs

    class FakePandas:
        DataFrame = FakeFrame

    frame = create_pandas_frame({'x': [1]}, pandas_module=FakePandas, copy=False)
    assert isinstance(frame, FakeFrame)
    assert frame.data == {'x': [1]}
    assert frame.kwargs == {'copy': False}


def test_create_polars_frame_uses_dataframe_class():
    class FakeFrame:
        def __init__(self, data, **kwargs):
            self.data = data
            self.kwargs = kwargs

    class FakePolars:
        DataFrame = FakeFrame

    frame = create_polars_frame({'x': [1]}, polars_module=FakePolars, orient='col')
    assert isinstance(frame, FakeFrame)
    assert frame.data == {'x': [1]}
    assert frame.kwargs == {'orient': 'col'}


def test_read_csv_uses_pandas():
    class FakePandas:
        @staticmethod
        def read_csv(path, **kwargs):
            return ('pandas', path, kwargs)

    result = read_csv('data.csv', pandas_module=FakePandas, sep='|')
    assert result == ('pandas', 'data.csv', {'sep': '|'})


def test_read_csv_uses_polars():
    class FakePolars:
        @staticmethod
        def read_csv(path, **kwargs):
            return ('polars', path, kwargs)

    result = read_csv('data.csv', polars_module=FakePolars, ignore_errors=True)
    assert result == ('polars', 'data.csv', {'ignore_errors': True})


def test_read_csv_falls_back_when_pandas_missing_reader():
    class FakePandas:
        read_csv = None

    class FakePolars:
        @staticmethod
        def read_csv(path, **kwargs):
            return ('polars', path, kwargs)

    result = read_csv(
        'data.csv', pandas_module=FakePandas, polars_module=FakePolars, has_header=False
    )
    assert result == ('polars', 'data.csv', {'has_header': False})


def test_read_csv_raises_when_modules_missing_readers(monkeypatch):
    class FakePandas:
        read_csv = None

    class FakePolars:
        read_csv = None

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: None)
    with pytest.raises(io_module.DependencyError):
        read_csv('data.csv', pandas_module=FakePandas, polars_module=FakePolars)


def test_read_csv_uses_optional_pandas(monkeypatch):
    class FakePandas:
        @staticmethod
        def read_csv(path, **kwargs):
            return ('pandas', path, kwargs)

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: FakePandas)
    result = read_csv('data.csv', sep=',')
    assert result == ('pandas', 'data.csv', {'sep': ','})


def test_read_csv_uses_optional_polars(monkeypatch):
    class FakePolars:
        @staticmethod
        def read_csv(path, **kwargs):
            return ('polars', path, kwargs)

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: FakePolars)
    result = read_csv('data.csv', ignore_errors=True)
    assert result == ('polars', 'data.csv', {'ignore_errors': True})


def test_write_csv_prefers_dataframe_method():
    class FakeFrame:
        def __init__(self):
            self.calls = []

        def to_csv(self, path, **kwargs):
            self.calls.append((path, kwargs))
            return 'ok'

    frame = FakeFrame()
    result = write_csv(frame, 'out.csv', index=False)
    assert result == 'ok'
    assert frame.calls == [('out.csv', {'index': False})]


def test_write_csv_prefers_polars_method():
    class FakeFrame:
        def __init__(self):
            self.calls = []

        def write_csv(self, path, **kwargs):
            self.calls.append((path, kwargs))
            return 'ok'

    frame = FakeFrame()
    result = write_csv(frame, 'out.csv', separator=';')
    assert result == 'ok'
    assert frame.calls == [('out.csv', {'separator': ';'})]


def test_write_csv_builds_pandas_frame_when_needed():
    class FakeFrame:
        def __init__(self, data):
            self.data = data

        def to_csv(self, path, **kwargs):
            return ('pandas', self.data, path, kwargs)

    class FakePandas:
        DataFrame = FakeFrame

    result = write_csv({'x': [1]}, 'out.csv', pandas_module=FakePandas, index=False)
    assert result == ('pandas', {'x': [1]}, 'out.csv', {'index': False})


def test_write_csv_builds_polars_frame_when_needed():
    class FakeFrame:
        def __init__(self, data):
            self.data = data

        def write_csv(self, path, **kwargs):
            return ('polars', self.data, path, kwargs)

    class FakePolars:
        DataFrame = FakeFrame

    result = write_csv({'x': [1]}, 'out.csv', polars_module=FakePolars, separator=';')
    assert result == ('polars', {'x': [1]}, 'out.csv', {'separator': ';'})


def test_write_csv_uses_optional_pandas(monkeypatch):
    class FakeFrame:
        def __init__(self, data):
            self.data = data

        def to_csv(self, path, **kwargs):
            return ('pandas', self.data, path, kwargs)

    class FakePandas:
        DataFrame = FakeFrame

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: FakePandas)
    result = write_csv({'x': [1]}, 'out.csv', index=True)
    assert result == ('pandas', {'x': [1]}, 'out.csv', {'index': True})


def test_write_csv_uses_optional_polars(monkeypatch):
    class FakeFrame:
        def __init__(self, data):
            self.data = data

        def write_csv(self, path, **kwargs):
            return ('polars', self.data, path, kwargs)

    class FakePolars:
        DataFrame = FakeFrame

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: FakePolars)
    result = write_csv({'x': [1]}, 'out.csv', separator=';')
    assert result == ('polars', {'x': [1]}, 'out.csv', {'separator': ';'})


def test_write_csv_optional_pandas_requires_dataframe(monkeypatch):
    class FakePandas:
        DataFrame = None

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: FakePandas)
    with pytest.raises(AttributeError):
        write_csv({'x': [1]}, 'out.csv')


def test_write_csv_optional_pandas_requires_writer(monkeypatch):
    class FakeFrame:
        def __init__(self, data):
            self.data = data

    class FakePandas:
        DataFrame = FakeFrame

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: FakePandas)
    with pytest.raises(AttributeError):
        write_csv({'x': [1]}, 'out.csv')


def test_write_csv_optional_polars_requires_dataframe(monkeypatch):
    class FakePolars:
        DataFrame = None

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: FakePolars)
    with pytest.raises(AttributeError):
        write_csv({'x': [1]}, 'out.csv')


def test_write_csv_optional_polars_requires_writer(monkeypatch):
    class FakeFrame:
        def __init__(self, data):
            self.data = data

    class FakePolars:
        DataFrame = FakeFrame

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: FakePolars)
    with pytest.raises(AttributeError):
        write_csv({'x': [1]}, 'out.csv')


def test_read_parquet_uses_pandas():
    class FakePandas:
        @staticmethod
        def read_parquet(path, **kwargs):
            return ('pandas', path, kwargs)

    result = read_parquet('data.parquet', pandas_module=FakePandas, engine='auto')
    assert result == ('pandas', 'data.parquet', {'engine': 'auto'})


def test_read_parquet_uses_polars():
    class FakePolars:
        @staticmethod
        def read_parquet(path, **kwargs):
            return ('polars', path, kwargs)

    result = read_parquet('data.parquet', polars_module=FakePolars, use_statistics=True)
    assert result == ('polars', 'data.parquet', {'use_statistics': True})


def test_read_parquet_falls_back_when_pandas_missing_reader():
    class FakePandas:
        read_parquet = None

    class FakePolars:
        @staticmethod
        def read_parquet(path, **kwargs):
            return ('polars', path, kwargs)

    result = read_parquet(
        'data.parquet', pandas_module=FakePandas, polars_module=FakePolars, use_statistics=False
    )
    assert result == ('polars', 'data.parquet', {'use_statistics': False})


def test_read_parquet_uses_optional_pandas(monkeypatch):
    class FakePandas:
        @staticmethod
        def read_parquet(path, **kwargs):
            return ('pandas', path, kwargs)

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: FakePandas)
    result = read_parquet('data.parquet', engine='auto')
    assert result == ('pandas', 'data.parquet', {'engine': 'auto'})


def test_read_parquet_uses_optional_polars(monkeypatch):
    class FakePolars:
        @staticmethod
        def read_parquet(path, **kwargs):
            return ('polars', path, kwargs)

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: FakePolars)
    result = read_parquet('data.parquet', use_statistics=True)
    assert result == ('polars', 'data.parquet', {'use_statistics': True})


def test_read_parquet_falls_back_to_optional_arrow(monkeypatch):
    class FakePandas:
        read_parquet = None

    class FakePolars:
        read_parquet = None

    class FakeParquet:
        @staticmethod
        def read_table(path, **kwargs):
            return ('arrow', path, kwargs)

    class FakeArrow:
        parquet = FakeParquet

    monkeypatch.setattr(io_module._PYARROW, 'require', lambda *_args, **_kwargs: FakeArrow)
    result = read_parquet('data.parquet', pandas_module=FakePandas, polars_module=FakePolars)
    assert result == ('arrow', 'data.parquet', {})


def test_read_parquet_optional_arrow_missing_reader(monkeypatch):
    class FakeArrow:
        parquet = object()

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._PYARROW, 'require', lambda *_args, **_kwargs: FakeArrow)
    with pytest.raises(AttributeError):
        read_parquet('data.parquet')


def test_read_parquet_falls_back_to_pyarrow():
    class FakeParquet:
        @staticmethod
        def read_table(path, **kwargs):
            return ('arrow', path, kwargs)

    class FakeArrow:
        parquet = FakeParquet

    result = read_parquet('data.parquet', arrow_module=FakeArrow, memory_map=True)
    assert result == ('arrow', 'data.parquet', {'memory_map': True})


def test_write_parquet_prefers_dataframe_method():
    class FakeFrame:
        def __init__(self):
            self.calls = []

        def to_parquet(self, path, **kwargs):
            self.calls.append((path, kwargs))
            return 'ok'

    frame = FakeFrame()
    result = write_parquet(frame, 'out.parquet', compression='zstd')
    assert result == 'ok'
    assert frame.calls == [('out.parquet', {'compression': 'zstd'})]


def test_write_parquet_prefers_polars_method():
    class FakeFrame:
        def __init__(self):
            self.calls = []

        def write_parquet(self, path, **kwargs):
            self.calls.append((path, kwargs))
            return 'ok'

    frame = FakeFrame()
    result = write_parquet(frame, 'out.parquet', compression='zstd')
    assert result == 'ok'
    assert frame.calls == [('out.parquet', {'compression': 'zstd'})]


def test_write_parquet_uses_pyarrow_when_no_dataframe_method():
    class FakeParquet:
        @staticmethod
        def write_table(table, path, **kwargs):
            return ('arrow', table, path, kwargs)

    class FakeArrow:
        parquet = FakeParquet

    table = object()
    result = write_parquet(table, 'out.parquet', arrow_module=FakeArrow, flavor='spark')
    assert result == ('arrow', table, 'out.parquet', {'flavor': 'spark'})


def test_read_feather_uses_pandas():
    class FakePandas:
        @staticmethod
        def read_feather(path, **kwargs):
            return ('pandas', path, kwargs)

    result = read_feather('data.feather', pandas_module=FakePandas, columns=['x'])
    assert result == ('pandas', 'data.feather', {'columns': ['x']})


def test_read_feather_uses_polars():
    class FakePolars:
        @staticmethod
        def read_ipc(path, **kwargs):
            return ('polars', path, kwargs)

    result = read_feather('data.feather', polars_module=FakePolars, memory_map=True)
    assert result == ('polars', 'data.feather', {'memory_map': True})


def test_read_feather_falls_back_when_pandas_missing_reader():
    class FakePandas:
        read_feather = None

    class FakePolars:
        @staticmethod
        def read_ipc(path, **kwargs):
            return ('polars', path, kwargs)

    result = read_feather(
        'data.feather', pandas_module=FakePandas, polars_module=FakePolars, memory_map=False
    )
    assert result == ('polars', 'data.feather', {'memory_map': False})


def test_read_feather_uses_optional_pandas(monkeypatch):
    class FakePandas:
        @staticmethod
        def read_feather(path, **kwargs):
            return ('pandas', path, kwargs)

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: FakePandas)
    result = read_feather('data.feather', columns=['x'])
    assert result == ('pandas', 'data.feather', {'columns': ['x']})


def test_read_feather_uses_optional_polars(monkeypatch):
    class FakePolars:
        @staticmethod
        def read_ipc(path, **kwargs):
            return ('polars', path, kwargs)

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: FakePolars)
    result = read_feather('data.feather', memory_map=True)
    assert result == ('polars', 'data.feather', {'memory_map': True})


def test_read_feather_falls_back_to_optional_arrow(monkeypatch):
    class FakePandas:
        read_feather = None

    class FakePolars:
        read_ipc = None

    class FakeFeather:
        @staticmethod
        def read_table(path, **kwargs):
            return ('arrow', path, kwargs)

    class FakeArrow:
        feather = FakeFeather

    monkeypatch.setattr(io_module._PYARROW, 'require', lambda *_args, **_kwargs: FakeArrow)
    result = read_feather('data.feather', pandas_module=FakePandas, polars_module=FakePolars)
    assert result == ('arrow', 'data.feather', {})


def test_read_feather_optional_arrow_missing_reader(monkeypatch):
    class FakeArrow:
        feather = object()

    monkeypatch.setattr(io_module._PANDAS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._POLARS, 'require', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(io_module._PYARROW, 'require', lambda *_args, **_kwargs: FakeArrow)
    with pytest.raises(AttributeError):
        read_feather('data.feather')


def test_read_feather_falls_back_to_pyarrow():
    class FakeFeather:
        @staticmethod
        def read_table(path, **kwargs):
            return ('arrow', path, kwargs)

    class FakeArrow:
        feather = FakeFeather

    result = read_feather('data.feather', arrow_module=FakeArrow, memory_map=True)
    assert result == ('arrow', 'data.feather', {'memory_map': True})


def test_write_feather_prefers_dataframe_method():
    class FakeFrame:
        def __init__(self):
            self.calls = []

        def to_feather(self, path, **kwargs):
            self.calls.append((path, kwargs))
            return 'ok'

    frame = FakeFrame()
    result = write_feather(frame, 'out.feather', compression='lz4')
    assert result == 'ok'
    assert frame.calls == [('out.feather', {'compression': 'lz4'})]


def test_write_feather_prefers_polars_method():
    class FakeFrame:
        def __init__(self):
            self.calls = []

        def write_ipc(self, path, **kwargs):
            self.calls.append((path, kwargs))
            return 'ok'

    frame = FakeFrame()
    result = write_feather(frame, 'out.feather', compression='lz4')
    assert result == 'ok'
    assert frame.calls == [('out.feather', {'compression': 'lz4'})]


def test_write_feather_uses_pyarrow_when_no_dataframe_method():
    class FakeFeather:
        @staticmethod
        def write_feather(table, path, **kwargs):
            return ('arrow', table, path, kwargs)

    class FakeArrow:
        feather = FakeFeather

    table = object()
    result = write_feather(table, 'out.feather', arrow_module=FakeArrow, compression='zstd')
    assert result == ('arrow', table, 'out.feather', {'compression': 'zstd'})


def test_create_pandas_frame_requires_dependency(monkeypatch):
    def _raise(*_args, **_kwargs):
        raise io_module.DependencyError('missing')

    monkeypatch.setattr(io_module._PANDAS, 'require', _raise)
    with pytest.raises(io_module.DependencyError):
        create_pandas_frame({'x': [1]})


def test_create_pandas_frame_requires_dataframe_class():
    class FakePandas:
        DataFrame = None

    with pytest.raises(AttributeError):
        create_pandas_frame({'x': [1]}, pandas_module=FakePandas)


def test_read_csv_requires_backend(monkeypatch):
    def _raise(*_args, **_kwargs):
        raise io_module.DependencyError('missing')

    monkeypatch.setattr(io_module._PANDAS, 'require', _raise)
    monkeypatch.setattr(io_module._POLARS, 'require', _raise)
    with pytest.raises(io_module.DependencyError):
        read_csv('data.csv')


def test_write_csv_requires_backend(monkeypatch):
    def _raise(*_args, **_kwargs):
        raise io_module.DependencyError('missing')

    monkeypatch.setattr(io_module._PANDAS, 'require', _raise)
    monkeypatch.setattr(io_module._POLARS, 'require', _raise)
    with pytest.raises(io_module.DependencyError):
        write_csv({'x': [1]}, 'out.csv')


def test_write_csv_requires_pandas_frame_class():
    class FakePandas:
        DataFrame = None

    with pytest.raises(AttributeError):
        write_csv({'x': [1]}, 'out.csv', pandas_module=FakePandas)


def test_write_csv_requires_polars_frame_class():
    class FakePolars:
        DataFrame = None

    with pytest.raises(AttributeError):
        write_csv({'x': [1]}, 'out.csv', polars_module=FakePolars)


def test_write_csv_requires_pandas_writer():
    class FakeFrame:
        def __init__(self, data):
            self.data = data

    class FakePandas:
        DataFrame = FakeFrame

    with pytest.raises(AttributeError):
        write_csv({'x': [1]}, 'out.csv', pandas_module=FakePandas)


def test_write_csv_requires_polars_writer():
    class FakeFrame:
        def __init__(self, data):
            self.data = data

    class FakePolars:
        DataFrame = FakeFrame

    with pytest.raises(AttributeError):
        write_csv({'x': [1]}, 'out.csv', polars_module=FakePolars)


def test_read_parquet_requires_arrow_reader():
    class FakeArrow:
        parquet = object()

    with pytest.raises(AttributeError):
        read_parquet('data.parquet', arrow_module=FakeArrow)


def test_read_parquet_requires_backend(monkeypatch):
    def _raise(*_args, **_kwargs):
        raise io_module.DependencyError('missing')

    monkeypatch.setattr(io_module._PANDAS, 'require', _raise)
    monkeypatch.setattr(io_module._POLARS, 'require', _raise)
    monkeypatch.setattr(io_module._PYARROW, 'require', _raise)
    with pytest.raises(io_module.DependencyError):
        read_parquet('data.parquet')


def test_write_parquet_requires_arrow_writer():
    class FakeArrow:
        parquet = object()

    with pytest.raises(AttributeError):
        write_parquet(object(), 'data.parquet', arrow_module=FakeArrow)


def test_write_parquet_requires_arrow(monkeypatch):
    def _raise(*_args, **_kwargs):
        raise io_module.DependencyError('missing')

    monkeypatch.setattr(io_module._PYARROW, 'require', _raise)
    with pytest.raises(io_module.DependencyError):
        write_parquet(object(), 'data.parquet')


def test_read_feather_requires_arrow_reader():
    class FakeArrow:
        feather = object()

    with pytest.raises(AttributeError):
        read_feather('data.feather', arrow_module=FakeArrow)


def test_read_feather_requires_backend(monkeypatch):
    def _raise(*_args, **_kwargs):
        raise io_module.DependencyError('missing')

    monkeypatch.setattr(io_module._PANDAS, 'require', _raise)
    monkeypatch.setattr(io_module._POLARS, 'require', _raise)
    monkeypatch.setattr(io_module._PYARROW, 'require', _raise)
    with pytest.raises(io_module.DependencyError):
        read_feather('data.feather')


def test_write_feather_requires_arrow_writer():
    class FakeArrow:
        feather = object()

    with pytest.raises(AttributeError):
        write_feather(object(), 'data.feather', arrow_module=FakeArrow)


def test_write_feather_requires_arrow(monkeypatch):
    def _raise(*_args, **_kwargs):
        raise io_module.DependencyError('missing')

    monkeypatch.setattr(io_module._PYARROW, 'require', _raise)
    with pytest.raises(io_module.DependencyError):
        write_feather(object(), 'data.feather')
