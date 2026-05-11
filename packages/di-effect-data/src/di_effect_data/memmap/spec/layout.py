"""Memmap layout helpers.

Responsibility: Normalize memmap layout primitives such as shape strings, layout kinds, and manifest metadata.
Usage: Import from memmap spec parsing, IO, and focused tests.
Boundary: Pure normalization helpers only; no IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Sequence
from typing import Tuple

from di_effect_data.memmap.spec.metadata import MEMMAP_LAYOUT_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHAPE_KEY

# ============================================================================
# Types and Constants
# ============================================================================

ALLOWED_MODES = ('r', 'r+', 'w+', 'c')
ALLOWED_ORDERS = ('C', 'F')
ALLOWED_LAYOUTS = ('file', 'dir')
DEFAULT_MANIFEST_NAME = 'memmap.manifest.json'
MANIFEST_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


def format_memmap_shape(shape: Sequence[int]) -> str:
    """Format a shape tuple into the metadata string form."""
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


def coerce_memmap_shape(value: object) -> Tuple[int, ...]:
    """Coerce shape metadata into a normalized tuple."""
    if isinstance(value, (list, tuple)):
        parts = []
        for item in value:
            if not isinstance(item, int):
                message = f'{MEMMAP_SHAPE_KEY} values must be integers'
                raise ValueError(message)  # noqa: TRY004
            parts.append(item)
        if not parts:
            message = f'{MEMMAP_SHAPE_KEY} cannot be empty'
            raise ValueError(message)
        return tuple(parts)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            message = f'{MEMMAP_SHAPE_KEY} cannot be empty'
            raise ValueError(message)
        raw = raw.replace('x', ',')
        raw_parts = [part.strip() for part in raw.split(',') if part.strip()]
        if not raw_parts:
            message = f'{MEMMAP_SHAPE_KEY} cannot be empty'
            raise ValueError(message)
        shape = []
        for part in raw_parts:
            try:
                dim = int(part)
            except ValueError as exc:
                message = f'{MEMMAP_SHAPE_KEY} must be comma-separated integers'
                raise ValueError(message) from exc
            shape.append(dim)
        return tuple(shape)
    message = f'{MEMMAP_SHAPE_KEY} must be a string or sequence of ints'
    raise TypeError(message)


def normalize_layout_value(value: object) -> str:
    """Normalize memmap layout metadata to file or dir."""
    if value is None:
        return 'file'
    if not isinstance(value, str):
        message = f'{MEMMAP_LAYOUT_KEY} must be a string'
        raise TypeError(message)
    normalized = value.strip().lower()
    if normalized not in ALLOWED_LAYOUTS:
        message = f'{MEMMAP_LAYOUT_KEY} must be one of: file, dir'
        raise ValueError(message)
    return normalized
