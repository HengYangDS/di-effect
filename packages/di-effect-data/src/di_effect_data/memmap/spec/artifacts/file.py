"""Memmap file spec model.

Responsibility: Represent a single-file memmap specification with normalized invariants.
Usage: Import from memmap IO helpers and focused tests.
Boundary: Data model only; no IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.memmap.spec.layout import ALLOWED_MODES
from di_effect_data.memmap.spec.layout import ALLOWED_ORDERS

# ============================================================================
# Public API
# ============================================================================


@frozen
class MemmapSpec:
    """Normalized memmap spec."""

    path: str
    dtype: str
    shape: Tuple[int, ...]
    mode: str = 'r'
    order: str = 'C'
    offset: int = 0

    def __attrs_post_init__(self) -> None:
        """Validate and normalize memmap spec fields."""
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
