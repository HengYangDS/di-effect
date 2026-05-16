"""Filesystem adapter IO helpers.

Responsibility: provide shared path and JSON helpers for filesystem governance runtime adapters.
Usage: import from concrete filesystem adapter modules.
Boundary: helper functions only; no runtime adapter invocation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Union

from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping

# ============================================================================
# Types and Constants
# ============================================================================

_PathRef = Union[str, Path]

# ============================================================================
# Public API
# ============================================================================


def target_dir(root: _PathRef, sink_ref: str) -> Path:
    """Return an absolute target directory for a root plus sink ref."""
    sink_path = Path(normalize_transition_runtime_text(sink_ref) or 'var/evidence')
    if sink_path.is_absolute():
        return sink_path
    return Path(root) / sink_path


def resolve_path(root: _PathRef, ref: str) -> Path:
    """Return one filesystem path from a root plus possibly-relative ref."""
    path = Path(ref)
    if path.is_absolute():
        return path
    return Path(root) / path


def path_ref(root: _PathRef, path: Path) -> str:
    """Return a readable path ref relative to root when possible."""
    try:
        return str(path.relative_to(Path(root)))
    except ValueError:
        return str(path)


def safe_filename_token(value: str) -> str:
    """Return a filesystem-safe filename token."""
    chars = []
    for char in value:
        if char.isalnum() or char in ('-', '_', '.'):
            chars.append(char)
        else:
            chars.append('_')
    return ''.join(chars) or 'evidence'


def write_json(path: Path, payload: Mapping[str, object]) -> None:
    """Write one deterministic JSON payload."""
    write_json_mapping(path, payload, indent=2, sort_keys=True)


def truncate(value: object, limit: int) -> str:
    """Return normalized text truncated to ``limit`` characters."""
    text = normalize_transition_runtime_text(value)
    if limit <= 0 or len(text) <= limit:
        return text
    return '{}...<truncated>'.format(text[:limit])
