"""Memmap specifications and metadata normalization.

Responsibility: Define memmap specifications and metadata normalization.
Usage: Use when defining or composing pipeline specs or plans.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MemmapDir',
    'MemmapDirSpec',
    'MemmapSpec',
    'format_memmap_shape',
    'memmap_dir_spec_from_metadata',
    'memmap_metadata',
    'memmap_spec_from_metadata',
]

# ============================================================================
# Types and Constants
# ============================================================================

_ALLOWED_MODES = ('r', 'r+', 'w+', 'c')
_ALLOWED_ORDERS = ('C', 'F')
_ALLOWED_LAYOUTS = ('file', 'dir')
_DEFAULT_MANIFEST_NAME = 'memmap.manifest.json'
_MANIFEST_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


@frozen
class MemmapSpec:
    """Normalized memmap spec.

    Attributes:
        path (str): Stored path.
        dtype (str): Stored dtype.
        shape (Tuple[int, ...]): Stored shape.
        mode (str): Stored mode.
        order (str): Stored order.
        offset (int): Stored offset.
    """

    path: str
    dtype: str
    shape: Tuple[int, ...]
    mode: str = 'r'
    order: str = 'C'
    offset: int = 0

    def __attrs_post_init__(self) -> None:
        """Validate and normalize memmap spec fields.

        Raises:
            ValueError: Raised when the operation fails.
        """
        object.__setattr__(self, 'path', normalize_non_empty_str(self.path, field='path'))
        object.__setattr__(self, 'dtype', normalize_non_empty_str(self.dtype, field='dtype'))
        if not isinstance(self.shape, tuple) or not self.shape:
            raise ValueError('shape must be a non-empty tuple')
        for dim in self.shape:
            if not isinstance(dim, int) or dim <= 0:
                raise ValueError('shape dimensions must be positive integers')
        if self.mode not in _ALLOWED_MODES:
            raise ValueError(f'mode must be one of {_ALLOWED_MODES}')
        if self.order not in _ALLOWED_ORDERS:
            raise ValueError(f'order must be one of {_ALLOWED_ORDERS}')
        if not isinstance(self.offset, int) or self.offset < 0:
            raise ValueError('offset must be a non-negative integer')


@frozen
class MemmapDirSpec:
    """Normalized memmap directory spec.

    Attributes:
        path (str): Stored path.
        dtype (str): Stored dtype.
        shape (Tuple[int, ...]): Stored shape.
        mode (str): Stored mode.
        order (str): Stored order.
        offset (int): Stored offset.
        manifest (str): Stored manifest.
        shard_rows (Optional[int]): Stored shard rows.
        files (Tuple[str, ...]): Stored files.
    """

    path: str
    dtype: str
    shape: Tuple[int, ...]
    mode: str = 'r'
    order: str = 'C'
    offset: int = 0
    manifest: str = _DEFAULT_MANIFEST_NAME
    shard_rows: Optional[int] = None
    files: Tuple[str, ...] = ()

    def __attrs_post_init__(self) -> None:
        """Validate and normalize memmap directory spec fields.

        Raises:
            ValueError: Raised when the operation fails.
        """
        object.__setattr__(self, 'path', normalize_non_empty_str(self.path, field='path'))
        object.__setattr__(self, 'dtype', normalize_non_empty_str(self.dtype, field='dtype'))
        if not isinstance(self.shape, tuple) or not self.shape:
            raise ValueError('shape must be a non-empty tuple')
        for dim in self.shape:
            if not isinstance(dim, int) or dim <= 0:
                raise ValueError('shape dimensions must be positive integers')
        if self.mode not in _ALLOWED_MODES:
            raise ValueError(f'mode must be one of {_ALLOWED_MODES}')
        if self.order not in _ALLOWED_ORDERS:
            raise ValueError(f'order must be one of {_ALLOWED_ORDERS}')
        if not isinstance(self.offset, int) or self.offset < 0:
            raise ValueError('offset must be a non-negative integer')
        object.__setattr__(
            self,
            'manifest',
            normalize_non_empty_str(self.manifest, field='memmap.manifest'),
        )
        if self.shard_rows is not None and (
            not isinstance(self.shard_rows, int)
            or isinstance(self.shard_rows, bool)
            or self.shard_rows <= 0
        ):
            raise ValueError('shard_rows must be a positive integer')
        if self.files:
            for name in self.files:
                normalize_non_empty_str(name, field='memmap.files')


@frozen
class MemmapDir:
    """Loaded memmap directory.

    Attributes:
        spec (MemmapDirSpec): Stored spec.
        files (Tuple[str, ...]): Stored files.
        arrays (Tuple[Any, ...]): Stored arrays.
        manifest (Mapping[str, object]): Stored manifest.
    """

    spec: MemmapDirSpec
    files: Tuple[str, ...]
    arrays: Tuple[Any, ...]
    manifest: Mapping[str, object]


def format_memmap_shape(shape: Sequence[int]) -> str:
    """Format a shape tuple into the metadata string form.

    Args:
        shape (Sequence[int]): Sequence of positive integer dimensions.

    Returns:
        str: Comma-separated shape string.

    Raises:
        TypeError: If the shape is not a sequence of integers.
        ValueError: If the shape is empty or contains invalid dimensions.
    """
    if not isinstance(shape, Sequence) or isinstance(shape, (str, bytes)):
        raise TypeError('shape must be a sequence of ints')
    values = []
    for dim in shape:
        if not isinstance(dim, int) or dim <= 0:
            raise ValueError('shape dimensions must be positive integers')
        values.append(str(dim))
    if not values:
        raise ValueError('shape cannot be empty')
    return ','.join(values)


def memmap_metadata(  # noqa: C901 - explicit metadata assembly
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
    """Build memmap metadata mapping.

    Args:
        dtype (str): Data type name.
        shape (Sequence[int]): Shape sequence.
        mode (Optional[str]): Optional memmap mode.
        order (Optional[str]): Optional memory order.
        offset (Optional[int]): Optional byte offset.
        layout (Optional[str]): Optional layout identifier.
        manifest (Optional[str]): Optional manifest filename.
        shard_rows (Optional[int]): Optional shard row count.
        files (Optional[Sequence[str]]): Optional list of file names for directory layout.

    Returns:
        Mapping[str, object]: Metadata mapping for memmap configuration.

    Raises:
        ValueError: If offset, shard_rows, or shape values are invalid.
        TypeError: If files is not a list or tuple.
    """
    payload: Dict[str, object] = {
        'memmap.dtype': normalize_non_empty_str(dtype, field='memmap.dtype'),
        'memmap.shape': format_memmap_shape(shape),
    }
    if mode is not None:
        payload['memmap.mode'] = normalize_non_empty_str(mode, field='memmap.mode')
    if order is not None:
        payload['memmap.order'] = normalize_non_empty_str(order, field='memmap.order')
    if offset is not None:
        if not isinstance(offset, int) or offset < 0:
            raise ValueError('memmap.offset must be a non-negative integer')
        payload['memmap.offset'] = offset
    if layout is not None:
        payload['memmap.layout'] = normalize_non_empty_str(
            layout,
            field='memmap.layout',
            lower=True,
        )
    if manifest is not None:
        payload['memmap.manifest'] = normalize_non_empty_str(
            manifest,
            field='memmap.manifest',
        )
    if shard_rows is not None:
        if not isinstance(shard_rows, int) or isinstance(shard_rows, bool) or shard_rows <= 0:
            raise ValueError('memmap.shard.rows must be a positive integer')
        payload['memmap.shard.rows'] = shard_rows
    if files is not None:
        if not isinstance(files, (list, tuple)):
            raise TypeError('memmap.files must be a list or tuple')
        names = []
        for name in files:
            names.append(normalize_non_empty_str(name, field='memmap.files'))
        payload['memmap.files'] = names
    return payload


def memmap_spec_from_metadata(
    metadata: Mapping[str, object],
    *,
    path_key: str,
    default_mode: str,
) -> MemmapSpec:
    """Build a memmap spec from metadata.

    Args:
        metadata (Mapping[str, object]): Metadata mapping containing memmap keys.
        path_key (str): Key containing the file path.
        default_mode (str): Mode to use when none is specified.

    Returns:
        MemmapSpec: Parsed memmap spec.

    Raises:
        TypeError: If metadata is not a mapping.
        ValueError: If required memmap fields are missing or invalid.
    """
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')
    path = metadata.get(path_key)
    if not path:
        raise ValueError(f'{path_key} is required for memmap')
    dtype = metadata.get('memmap.dtype')
    if not dtype:
        raise ValueError('memmap.dtype is required for memmap')
    shape = metadata.get('memmap.shape')
    if shape is None:
        raise ValueError('memmap.shape is required for memmap')
    mode = metadata.get('memmap.mode') or default_mode
    order = metadata.get('memmap.order') or 'C'
    offset = _coerce_int(metadata.get('memmap.offset'), default=0)
    shape_tuple = _coerce_shape(shape)
    return MemmapSpec(
        path=str(path),
        dtype=str(dtype),
        shape=shape_tuple,
        mode=str(mode),
        order=str(order),
        offset=offset,
    )


def memmap_dir_spec_from_metadata(
    metadata: Mapping[str, object],
    *,
    path_key: str,
    default_mode: str,
) -> MemmapDirSpec:
    """Build a memmap directory spec from metadata.

    Args:
        metadata (Mapping[str, object]): Metadata mapping containing memmap keys.
        path_key (str): Key containing the directory path.
        default_mode (str): Mode to use when none is specified.

    Returns:
        MemmapDirSpec: Parsed memmap directory spec.

    Raises:
        TypeError: If metadata or file list types are invalid.
        ValueError: If required memmap fields are missing or invalid.
    """
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')
    path = metadata.get(path_key)
    if not path:
        raise ValueError(f'{path_key} is required for memmap')
    dtype = metadata.get('memmap.dtype')
    if not dtype:
        raise ValueError('memmap.dtype is required for memmap')
    shape = metadata.get('memmap.shape')
    if shape is None:
        raise ValueError('memmap.shape is required for memmap')
    mode = metadata.get('memmap.mode') or default_mode
    order = metadata.get('memmap.order') or 'C'
    offset = _coerce_int(metadata.get('memmap.offset'), default=0)
    manifest = metadata.get('memmap.manifest') or _DEFAULT_MANIFEST_NAME
    shard_rows = metadata.get('memmap.shard.rows')
    files = metadata.get('memmap.files')
    layout = _normalize_layout(metadata.get('memmap.layout'))
    if layout != 'dir':
        raise ValueError('memmap.layout must be dir for memmap directory')
    shape_tuple = _coerce_shape(shape)
    file_list: Tuple[str, ...] = ()
    if files is not None:
        if not isinstance(files, (list, tuple)):
            raise TypeError('memmap.files must be a list or tuple')
        file_list = tuple(normalize_non_empty_str(name, field='memmap.files') for name in files)
    return MemmapDirSpec(
        path=str(path),
        dtype=str(dtype),
        shape=shape_tuple,
        mode=str(mode),
        order=str(order),
        offset=offset,
        manifest=str(manifest),
        shard_rows=_coerce_int(shard_rows, default=0) if shard_rows is not None else None,
        files=file_list,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_shape(value: object) -> Tuple[int, ...]:
    """Coerce shape.

    Args:
        value (object): Input value.

    Returns:
        Tuple[int, ...]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
        TypeError: Raised when the operation fails.
    """
    if isinstance(value, (list, tuple)):
        parts = []
        for item in value:
            if not isinstance(item, int):
                raise ValueError('memmap.shape values must be integers')  # noqa: TRY004
            parts.append(item)
        if not parts:
            raise ValueError('memmap.shape cannot be empty')
        return tuple(parts)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            raise ValueError('memmap.shape cannot be empty')
        raw = raw.replace('x', ',')
        raw_parts = [part.strip() for part in raw.split(',') if part.strip()]
        if not raw_parts:
            raise ValueError('memmap.shape cannot be empty')
        shape = []
        for part in raw_parts:
            try:
                dim = int(part)
            except ValueError as exc:
                raise ValueError('memmap.shape must be comma-separated integers') from exc
            shape.append(dim)
        return tuple(shape)
    raise TypeError('memmap.shape must be a string or sequence of ints')


def _normalize_layout(value: object) -> str:
    """Normalize layout.

    Args:
        value (object): Input value.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if value is None:
        return 'file'
    if not isinstance(value, str):
        raise TypeError('memmap.layout must be a string')
    normalized = value.strip().lower()
    if normalized not in _ALLOWED_LAYOUTS:
        raise ValueError('memmap.layout must be one of: file, dir')
    return normalized


def _coerce_int(value: object, default: int = 0) -> int:
    """Coerce int.

    Args:
        value (object): Input value.
        default (int): Input default.

    Returns:
        int: Computed result.
    """
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default
