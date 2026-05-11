"""Filesystem helpers for the canonical data package.

Responsibility: Provide lightweight fsspec open helpers.
Usage: Use to open remote paths with storage options.
Boundary: No caching or lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_FSSPEC

# ============================================================================
# Types and Constants
# ============================================================================

_FSSPEC = data_runtime_optional_dependency(DEPENDENCY_FSSPEC)

# ============================================================================
# Public API
# ============================================================================


def filesystem_for(
    protocol: str,
    *,
    storage_options: Optional[Mapping[str, object]] = None,
    fsspec_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Build an fsspec filesystem for a protocol."""
    protocol = normalize_non_empty_str(protocol, field='protocol')
    fsspec = _resolve_fsspec(fsspec_module)
    filesystem = getattr(fsspec, 'filesystem', None)
    filesystem = require_callable(filesystem, message='fsspec.filesystem not found')
    options = dict(storage_options or {})
    options.update(kwargs)
    return filesystem(protocol, **options)


def open_file(
    path: str,
    *,
    mode: str = 'rb',
    storage_options: Optional[Mapping[str, object]] = None,
    fsspec_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Open a single file via fsspec."""
    path = normalize_non_empty_str(path, field='path')
    fsspec = _resolve_fsspec(fsspec_module)
    opener = getattr(fsspec, 'open', None)
    opener = require_callable(opener, message='fsspec.open not found')
    options = dict(storage_options or {})
    options.update(kwargs)
    return opener(path, mode=mode, **options)


def open_files(
    paths: Sequence[str],
    *,
    mode: str = 'rb',
    storage_options: Optional[Mapping[str, object]] = None,
    fsspec_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Open multiple files via fsspec."""
    if not paths:
        raise ValueError('paths must be a non-empty sequence')
    fsspec = _resolve_fsspec(fsspec_module)
    opener = getattr(fsspec, 'open_files', None)
    opener = require_callable(opener, message='fsspec.open_files not found')
    options = dict(storage_options or {})
    options.update(kwargs)
    return opener(list(paths), mode=mode, **options)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_fsspec(module: Optional[object]) -> object:
    """Resolve fsspec."""
    if module is not None:
        return module
    return _FSSPEC.require('di_effect_data.io.storage.filesystem')
