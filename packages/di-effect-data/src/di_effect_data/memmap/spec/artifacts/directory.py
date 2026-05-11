"""Memmap directory spec models.

Responsibility: Represent directory-backed memmap specs and loaded memmap directory payloads.
Usage: Import from memmap IO helpers and focused tests.
Boundary: Data models only; no IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.memmap.spec.layout import ALLOWED_MODES
from di_effect_data.memmap.spec.layout import ALLOWED_ORDERS
from di_effect_data.memmap.spec.layout import DEFAULT_MANIFEST_NAME
from di_effect_data.memmap.spec.metadata import MEMMAP_FILES_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_MANIFEST_KEY

# ============================================================================
# Public API
# ============================================================================


@frozen
class MemmapDirSpec:
    """Normalized memmap directory spec."""

    path: str
    dtype: str
    shape: Tuple[int, ...]
    mode: str = 'r'
    order: str = 'C'
    offset: int = 0
    manifest: str = DEFAULT_MANIFEST_NAME
    shard_rows: Optional[int] = None
    files: Tuple[str, ...] = ()

    def __attrs_post_init__(self) -> None:
        """Validate and normalize memmap directory spec fields."""
        object.__setattr__(self, 'path', normalize_non_empty_str(self.path, field='path'))
        object.__setattr__(self, 'dtype', normalize_non_empty_str(self.dtype, field='dtype'))
        if not isinstance(self.shape, tuple) or not self.shape:
            raise ValueError('shape must be a non-empty tuple')
        for dim in self.shape:
            if not isinstance(dim, int) or dim <= 0:
                raise ValueError('shape dimensions must be positive integers')
        if self.mode not in ALLOWED_MODES:
            raise ValueError(f'mode must be one of {ALLOWED_MODES}')
        if self.order not in ALLOWED_ORDERS:
            raise ValueError(f'order must be one of {ALLOWED_ORDERS}')
        if not isinstance(self.offset, int) or self.offset < 0:
            raise ValueError('offset must be a non-negative integer')
        object.__setattr__(
            self,
            'manifest',
            normalize_non_empty_str(self.manifest, field=MEMMAP_MANIFEST_KEY),
        )
        if self.shard_rows is not None and (
            not isinstance(self.shard_rows, int)
            or isinstance(self.shard_rows, bool)
            or self.shard_rows <= 0
        ):
            raise ValueError('shard_rows must be a positive integer')
        if self.files:
            for name in self.files:
                normalize_non_empty_str(name, field=MEMMAP_FILES_KEY)


@frozen
class MemmapDir:
    """Loaded memmap directory."""

    spec: MemmapDirSpec
    files: Tuple[str, ...]
    arrays: Tuple[Any, ...]
    manifest: Mapping[str, object]
