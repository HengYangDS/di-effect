"""File connector helpers.

Responsibility: Read and write file-based sources and sinks.
Usage: Use when metadata targets local file formats.
Boundary: No storage orchestration beyond local paths.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_adapters.object_store import coerce_object_payload_bytes
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.dataeng.csv_io import read_csv_rows
from di_effect_data.dataeng.csv_io import write_csv_rows
from di_effect_data.dataeng.io_connectors.base import _count_rows
from di_effect_data.dataeng.io_connectors.base import _resolve_params
from di_effect_data.dataeng.io_connectors.base import _resolve_path
from di_effect_data.dataeng.io_connectors.base import _write_jsonl
from di_effect_data.dataframe.io import read_feather
from di_effect_data.dataframe.io import read_parquet
from di_effect_data.dataframe.io import write_csv
from di_effect_data.dataframe.io import write_feather
from di_effect_data.dataframe.io import write_parquet
from di_effect_stdlib.config.loaders.files import load_json_document
from di_effect_stdlib.config.loaders.files import load_jsonl_documents
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_file_source',
    'write_file_sink',
]

# ============================================================================
# Public API
# ============================================================================


def read_file_source(
    metadata: Mapping[str, object],
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
) -> object:
    """Read a local file source based on source.format.

    Args:
        metadata (Mapping[str, object]): Source metadata describing the file payload.
        pandas_module (Optional[object]): Optional pandas module override.
        polars_module (Optional[object]): Optional polars module override.
        arrow_module (Optional[object]): Optional pyarrow module override.

    Returns:
        object: Decoded file payload.

    Raises:
        ValueError: If the source format is unsupported.
    """
    path = Path(_resolve_path(metadata, 'source.path'))
    fmt = normalize_non_empty_str(metadata.get('source.format'), field='source.format', lower=True)
    params = _resolve_params(metadata, 'source.params')
    encoding = str(params.get('encoding') or 'utf-8')
    infer_types = bool(params.get('infer_types', False))

    if fmt == 'csv':
        return read_csv_rows(path, infer_types=infer_types, encoding=encoding, params=params)
    if fmt == 'json':
        payload = load_json_document(path, encoding=encoding)
        return list(payload) if isinstance(payload, list) else payload
    if fmt == 'jsonl':
        return load_jsonl_documents(path, encoding=encoding)
    if fmt == 'parquet':
        return read_parquet(
            str(path),
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    if fmt == 'feather':
        return read_feather(
            str(path),
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    if fmt == 'binlog-jsonl':
        return read_file_source(
            {**metadata, 'source.format': 'jsonl'},
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    raise ValueError('unsupported source.format for file source')


def write_file_sink(
    metadata: Mapping[str, object],
    data: object,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
) -> object:
    """Write to a local file sink based on sink.format.

    Args:
        metadata (Mapping[str, object]): Sink metadata describing the file target.
        data (object): Payload to write.
        pandas_module (Optional[object]): Optional pandas module override.
        polars_module (Optional[object]): Optional polars module override.
        arrow_module (Optional[object]): Optional pyarrow module override.

    Returns:
        object: Write result such as bytes written or row count.

    Raises:
        ValueError: If the sink format is unsupported or JSONL input is invalid.
    """
    path = Path(_resolve_path(metadata, 'sink.path'))
    fmt = normalize_non_empty_str(metadata.get('sink.format'), field='sink.format', lower=True)
    params = _resolve_params(metadata, 'sink.params')
    encoding = str(params.get('encoding') or 'utf-8')

    if isinstance(data, (bytes, bytearray, memoryview)):
        payload = coerce_object_payload_bytes(data)
        path.write_bytes(payload)
        return len(payload)
    if isinstance(data, str):
        write_text(path, data, encoding=encoding)
        return len(data.encode(encoding))

    if fmt == 'csv':
        if isinstance(data, (list, tuple)) and data and isinstance(data[0], Mapping):
            write_csv_rows(path, data, encoding=encoding, params=params)
            return len(data)
        return write_csv(data, str(path), pandas_module=pandas_module, polars_module=polars_module)
    if fmt == 'json':
        write_json_document(path, data, encoding=encoding)
        return _count_rows(data) or 1
    if fmt == 'jsonl':
        if isinstance(data, (list, tuple)) and data and isinstance(data[0], Mapping):
            _write_jsonl(path, data, encoding=encoding)
            return len(data)
        raise ValueError('jsonl sink expects a list of mappings')
    if fmt == 'parquet':
        return write_parquet(
            data,
            str(path),
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    if fmt == 'feather':
        return write_feather(
            data,
            str(path),
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    raise ValueError('unsupported sink.format for file sink')
