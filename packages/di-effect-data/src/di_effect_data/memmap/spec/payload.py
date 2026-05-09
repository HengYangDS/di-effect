"""Memmap metadata payload helpers.

Responsibility: translate memmap metadata payloads to and from spec objects.
Usage: import when building memmap step metadata or parsing memmap source and sink metadata.
Boundary: metadata translation only; no IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.memmap.spec.artifacts.directory import MemmapDirSpec
from di_effect_data.memmap.spec.artifacts.file import MemmapSpec
from di_effect_data.memmap.spec.layout import DEFAULT_MANIFEST_NAME
from di_effect_data.memmap.spec.layout import coerce_memmap_shape
from di_effect_data.memmap.spec.layout import format_memmap_shape
from di_effect_data.memmap.spec.layout import normalize_layout_value
from di_effect_data.memmap.spec.metadata import MEMMAP_DTYPE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_FILES_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_LAYOUT_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_MANIFEST_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_MODE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_OFFSET_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_ORDER_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHAPE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHARD_ROWS_KEY

# ============================================================================
# Public API
# ============================================================================


def build_memmap_metadata(
    *,
    dtype: str,
    shape: Sequence[int],
    mode: Optional[str] = None,
    order: Optional[str] = None,
    offset: Optional[int] = None,
    layout: Optional[str] = None,
    manifest: Optional[str] = None,
    shard_rows: Optional[int] = None,
    files: Optional[Sequence[str]] = None,
) -> Mapping[str, object]:
    """Build one normalized memmap metadata mapping."""
    payload: Dict[str, object] = {
        MEMMAP_DTYPE_KEY: normalize_non_empty_str(dtype, field=MEMMAP_DTYPE_KEY),
        MEMMAP_SHAPE_KEY: format_memmap_shape(shape),
    }
    if mode is not None:
        payload[MEMMAP_MODE_KEY] = normalize_non_empty_str(mode, field=MEMMAP_MODE_KEY)
    if order is not None:
        payload[MEMMAP_ORDER_KEY] = normalize_non_empty_str(order, field=MEMMAP_ORDER_KEY)
    if offset is not None:
        if not isinstance(offset, int) or offset < 0:
            message = f'{MEMMAP_OFFSET_KEY} must be a non-negative integer'
            raise ValueError(message)
        payload[MEMMAP_OFFSET_KEY] = offset
    if layout is not None:
        payload[MEMMAP_LAYOUT_KEY] = normalize_non_empty_str(
            layout,
            field=MEMMAP_LAYOUT_KEY,
            lower=True,
        )
    if manifest is not None:
        payload[MEMMAP_MANIFEST_KEY] = normalize_non_empty_str(
            manifest,
            field=MEMMAP_MANIFEST_KEY,
        )
    if shard_rows is not None:
        if not isinstance(shard_rows, int) or isinstance(shard_rows, bool) or shard_rows <= 0:
            message = f'{MEMMAP_SHARD_ROWS_KEY} must be a positive integer'
            raise ValueError(message)
        payload[MEMMAP_SHARD_ROWS_KEY] = shard_rows
    if files is not None:
        payload[MEMMAP_FILES_KEY] = list(_resolve_file_list(files))
    return payload


def memmap_spec_from_metadata(
    metadata: Mapping[str, object],
    *,
    path_key: str,
    default_mode: str,
) -> MemmapSpec:
    """Build one memmap file spec from metadata."""
    path, dtype, shape, mode, order, offset = _resolve_common_spec_fields(
        metadata,
        path_key=path_key,
        default_mode=default_mode,
    )
    return MemmapSpec(
        path=path,
        dtype=dtype,
        shape=shape,
        mode=mode,
        order=order,
        offset=offset,
    )


def memmap_dir_spec_from_metadata(
    metadata: Mapping[str, object],
    *,
    path_key: str,
    default_mode: str,
) -> MemmapDirSpec:
    """Build one memmap directory spec from metadata."""
    path, dtype, shape, mode, order, offset = _resolve_common_spec_fields(
        metadata,
        path_key=path_key,
        default_mode=default_mode,
    )
    layout = normalize_layout_value(metadata.get(MEMMAP_LAYOUT_KEY))
    if layout != 'dir':
        message = f'{MEMMAP_LAYOUT_KEY} must be dir for memmap directory'
        raise ValueError(message)
    manifest = normalize_non_empty_str(
        metadata.get(MEMMAP_MANIFEST_KEY) or DEFAULT_MANIFEST_NAME,
        field=MEMMAP_MANIFEST_KEY,
    )
    shard_rows = metadata.get(MEMMAP_SHARD_ROWS_KEY)
    return MemmapDirSpec(
        path=path,
        dtype=dtype,
        shape=shape,
        mode=mode,
        order=order,
        offset=offset,
        manifest=manifest,
        shard_rows=normalize_int(shard_rows, default=0) if shard_rows is not None else None,
        files=_resolve_file_list(metadata.get(MEMMAP_FILES_KEY)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _require_metadata_mapping(metadata: Mapping[str, object]) -> Mapping[str, object]:
    """Require one metadata mapping."""
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')
    return metadata


def _resolve_common_spec_fields(
    metadata: Mapping[str, object],
    *,
    path_key: str,
    default_mode: str,
) -> Tuple[str, str, Tuple[int, ...], str, str, int]:
    """Resolve fields shared by file and directory memmap specs."""
    resolved = _require_metadata_mapping(metadata)
    path = normalize_non_empty_str(resolved.get(path_key), field=path_key)
    dtype = normalize_non_empty_str(resolved.get(MEMMAP_DTYPE_KEY), field=MEMMAP_DTYPE_KEY)
    shape_value = resolved.get(MEMMAP_SHAPE_KEY)
    if shape_value is None:
        message = f'{MEMMAP_SHAPE_KEY} is required for memmap'
        raise ValueError(message)
    return (
        path,
        dtype,
        coerce_memmap_shape(shape_value),
        normalize_non_empty_str(
            resolved.get(MEMMAP_MODE_KEY) or default_mode, field=MEMMAP_MODE_KEY
        ),
        normalize_non_empty_str(resolved.get(MEMMAP_ORDER_KEY) or 'C', field=MEMMAP_ORDER_KEY),
        normalize_int(resolved.get(MEMMAP_OFFSET_KEY), default=0),
    )


def _resolve_file_list(value: object) -> Tuple[str, ...]:
    """Resolve optional memmap file names."""
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        message = f'{MEMMAP_FILES_KEY} must be a list or tuple'
        raise TypeError(message)
    return tuple(normalize_non_empty_str(name, field=MEMMAP_FILES_KEY) for name in value)
