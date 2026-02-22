"""Fake dataframe engines for the DataFrame I/O example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

# ============================================================================
# Helpers
# ============================================================================


class _FakePandasFrame:
    def __init__(self, data: Any, **kwargs: Any) -> None:
        self.data = data
        self.kwargs = kwargs

    def to_csv(self, path: str, **kwargs: Any) -> Any:
        return ('pandas', 'csv', self.data, path, kwargs)

    def to_parquet(self, path: str, **kwargs: Any) -> Any:
        return ('pandas', 'parquet', self.data, path, kwargs)

    def to_feather(self, path: str, **kwargs: Any) -> Any:
        return ('pandas', 'feather', self.data, path, kwargs)


class _FakePandas:
    DataFrame = _FakePandasFrame

    @staticmethod
    def read_csv(path: str, **kwargs: Any) -> Any:
        return ('pandas', 'csv', path, kwargs)

    @staticmethod
    def read_parquet(path: str, **kwargs: Any) -> Any:
        return ('pandas', 'parquet', path, kwargs)

    @staticmethod
    def read_feather(path: str, **kwargs: Any) -> Any:
        return ('pandas', 'feather', path, kwargs)


class _FakePolarsFrame:
    def __init__(self, data: Any, **kwargs: Any) -> None:
        self.data = data
        self.kwargs = kwargs

    def write_csv(self, path: str, **kwargs: Any) -> Any:
        return ('polars', 'csv', self.data, path, kwargs)

    def write_parquet(self, path: str, **kwargs: Any) -> Any:
        return ('polars', 'parquet', self.data, path, kwargs)

    def write_ipc(self, path: str, **kwargs: Any) -> Any:
        return ('polars', 'feather', self.data, path, kwargs)


class _FakePolars:
    DataFrame = _FakePolarsFrame

    @staticmethod
    def read_csv(path: str, **kwargs: Any) -> Any:
        return ('polars', 'csv', path, kwargs)

    @staticmethod
    def read_parquet(path: str, **kwargs: Any) -> Any:
        return ('polars', 'parquet', path, kwargs)

    @staticmethod
    def read_ipc(path: str, **kwargs: Any) -> Any:
        return ('polars', 'feather', path, kwargs)


class _FakeArrowParquet:
    @staticmethod
    def read_table(path: str, **kwargs: Any) -> Any:
        return ('arrow', 'parquet', path, kwargs)

    @staticmethod
    def write_table(table: Any, path: str, **kwargs: Any) -> Any:
        return ('arrow', 'parquet', table, path, kwargs)


class _FakeArrowFeather:
    @staticmethod
    def read_table(path: str, **kwargs: Any) -> Any:
        return ('arrow', 'feather', path, kwargs)

    @staticmethod
    def write_feather(table: Any, path: str, **kwargs: Any) -> Any:
        return ('arrow', 'feather', table, path, kwargs)


class _FakeArrow:
    parquet = _FakeArrowParquet
    feather = _FakeArrowFeather
