"""Demo payload builder for the DataFrame I/O example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_data.io.tabular.formats.csv.frame import read_csv
from di_effect_data.io.tabular.formats.csv.frame import write_csv
from di_effect_data.io.tabular.formats.feather import read_feather
from di_effect_data.io.tabular.formats.feather import write_feather
from di_effect_data.io.tabular.formats.parquet import read_parquet
from di_effect_data.io.tabular.formats.parquet import write_parquet
from di_effect_data.io.tabular.frames.pandas import create_pandas_frame
from di_effect_data.io.tabular.frames.polars import create_polars_frame
from examples.data_platform.ingestion._dataframe_io.constants import CSV_INPUT
from examples.data_platform.ingestion._dataframe_io.constants import CSV_OUTPUT
from examples.data_platform.ingestion._dataframe_io.constants import FEATHER_COMPRESSION
from examples.data_platform.ingestion._dataframe_io.constants import FEATHER_INPUT
from examples.data_platform.ingestion._dataframe_io.constants import FEATHER_OUTPUT
from examples.data_platform.ingestion._dataframe_io.constants import PARQUET_COMPRESSION
from examples.data_platform.ingestion._dataframe_io.constants import PARQUET_INPUT
from examples.data_platform.ingestion._dataframe_io.constants import PARQUET_OUTPUT
from examples.data_platform.ingestion._dataframe_io.fakes import _FakeArrow
from examples.data_platform.ingestion._dataframe_io.fakes import _FakePandas
from examples.data_platform.ingestion._dataframe_io.fakes import _FakePolars

# ============================================================================
# Public API
# ============================================================================


def build_dataframe_io_demo() -> dict[str, Any]:
    """Build a DataFrame I/O payload using stubbed engines."""
    pandas_frame = create_pandas_frame(
        {"close": [10.0]},
        pandas_module=_FakePandas,
        copy=False,
    )
    polars_frame = create_polars_frame(
        {"close": [10.2]},
        polars_module=_FakePolars,
    )

    return {
        "csv_read": read_csv(CSV_INPUT, pandas_module=_FakePandas),
        "csv_write": write_csv(pandas_frame, CSV_OUTPUT, index=False),
        "parquet_read": read_parquet(PARQUET_INPUT, polars_module=_FakePolars),
        "parquet_write": write_parquet(
            polars_frame,
            PARQUET_OUTPUT,
            compression=PARQUET_COMPRESSION,
        ),
        "feather_read": read_feather(FEATHER_INPUT, arrow_module=_FakeArrow),
        "feather_write": write_feather(
            polars_frame,
            FEATHER_OUTPUT,
            compression=FEATHER_COMPRESSION,
        ),
    }
