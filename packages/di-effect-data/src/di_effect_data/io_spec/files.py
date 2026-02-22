"""File IO spec helpers.

Responsibility: Build file source/sink specs for pipeline metadata.
Usage: Use when describing local file IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_data.io_spec._shared import _file_spec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'file_source',
    'file_sink',
]

# ============================================================================
# Public API
# ============================================================================


def file_source(
    path: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a file source spec.

    Args:
        path: File path.
        fmt: Data format identifier.
        params: Optional format-specific parameters.

    Returns:
        Source spec mapping.
    """
    return _file_spec('source', path=path, fmt=fmt, params=params)


def file_sink(
    path: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a file sink spec.

    Args:
        path: File path.
        fmt: Data format identifier.
        params: Optional format-specific parameters.

    Returns:
        Sink spec mapping.
    """
    return _file_spec('sink', path=path, fmt=fmt, params=params)
