"""Tools Layer: DataFrame I/O Utilities.

Architecture Layer: Tools (Composition Utilities)
Tool: DataFrame I/O helpers for CSV, Parquet, Feather
Reference: di-effect-dataframe package

Run: python -m examples.data_ingestion.dataframe_io
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict

from di_effect_dataframe.frames import create_polars_frame
from di_effect_dataframe.io import create_pandas_frame
from di_effect_dataframe.io import read_csv
from di_effect_dataframe.io import read_feather
from di_effect_dataframe.io import read_parquet
from di_effect_dataframe.io import write_csv
from di_effect_dataframe.io import write_feather
from di_effect_dataframe.io import write_parquet

# ============================================================================
# Public API
# ============================================================================


def build_dataframe_io_demo() -> Dict[str, Any]:
    """Build a DataFrame I/O payload using stubbed engines."""
    pandas_frame = create_pandas_frame(
        {'close': [10.0]},
        pandas_module=_FakePandas,
        copy=False,
    )
    polars_frame = create_polars_frame(
        {'close': [10.2]},
        polars_module=_FakePolars,
    )

    return {
        'csv_read': read_csv('a_share_daily.csv', pandas_module=_FakePandas),
        'csv_write': write_csv(pandas_frame, 'a_share_daily_out.csv', index=False),
        'parquet_read': read_parquet(
            'a_share_daily.parquet',
            polars_module=_FakePolars,
        ),
        'parquet_write': write_parquet(
            polars_frame,
            'a_share_daily_out.parquet',
            compression='zstd',
        ),
        'feather_read': read_feather(
            'a_share_daily.feather',
            arrow_module=_FakeArrow,
        ),
        'feather_write': write_feather(
            polars_frame,
            'a_share_daily_out.feather',
            compression='lz4',
        ),
    }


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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_dataframe_io_demo()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
