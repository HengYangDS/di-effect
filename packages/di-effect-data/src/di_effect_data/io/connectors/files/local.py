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

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.access import require_path
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.semantics import SINK_FORMAT_KEY
from di_effect_data.io.connectors.semantics import SINK_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SOURCE_FORMAT_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PATH_KEY
from di_effect_data.io.connectors.tabular.jsonl import write_jsonl
from di_effect_data.io.connectors.tabular.rows import count_rows
from di_effect_data.io.connectors.tabular.rows import mapping_rows
from di_effect_data.io.tabular.formats.csv.frame import write_csv
from di_effect_data.io.tabular.formats.csv.rows import read_csv_rows
from di_effect_data.io.tabular.formats.csv.rows import write_csv_rows
from di_effect_data.io.tabular.formats.feather import read_feather
from di_effect_data.io.tabular.formats.feather import write_feather
from di_effect_data.io.tabular.formats.parquet import read_parquet
from di_effect_data.io.tabular.formats.parquet import write_parquet
from di_effect_stdlib.config.loaders.formats.json.load import load_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.jsonl.load import load_jsonl_documents
from di_effect_stdlib.io.text import write_text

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
    """Read a local file source based on source.format."""
    path = Path(require_path(metadata, SOURCE_PATH_KEY))
    fmt = normalize_non_empty_str(
        metadata.get(SOURCE_FORMAT_KEY),
        field=SOURCE_FORMAT_KEY,
        lower=True,
    )
    params = resolve_params(metadata, SOURCE_PARAMS_KEY)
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
            {**metadata, SOURCE_FORMAT_KEY: 'jsonl'},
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
    """Write to a local file sink based on sink.format."""
    path = Path(require_path(metadata, SINK_PATH_KEY))
    fmt = normalize_non_empty_str(
        metadata.get(SINK_FORMAT_KEY),
        field=SINK_FORMAT_KEY,
        lower=True,
    )
    params = resolve_params(metadata, SINK_PARAMS_KEY)
    encoding = str(params.get('encoding') or 'utf-8')

    if isinstance(data, (bytes, bytearray, memoryview)):
        payload = coerce_object_payload_bytes(data)
        path.write_bytes(payload)
        return len(payload)
    if isinstance(data, str):
        write_text(path, data, encoding=encoding)
        return len(data.encode(encoding))

    if fmt == 'csv':
        row_list = mapping_rows(data)
        if row_list is not None:
            write_csv_rows(path, row_list, encoding=encoding, params=params)
            return len(row_list)
        return write_csv(data, str(path), pandas_module=pandas_module, polars_module=polars_module)
    if fmt == 'json':
        write_json_document(path, data, encoding=encoding)
        return count_rows(data) or 1
    if fmt == 'jsonl':
        row_list = mapping_rows(data)
        if row_list is not None:
            write_jsonl(path, row_list, encoding=encoding)
            return len(row_list)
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
