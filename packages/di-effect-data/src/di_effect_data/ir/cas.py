"""Content-addressable storage helpers for IR artifacts.

Responsibility: Store and locate IR artifacts by hash.
Usage: Use for local CAS storage of IR payloads.
Boundary: Local filesystem only; no remote backends.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_data.ir.constants import DEFAULT_IR_CAS_ROOT
from di_effect_data.ir.constants import IR_CAS_ENV
from di_effect_data.script_registry import compute_hash_text
from di_effect_stdlib.config.loaders.files import dump_json_document
from di_effect_stdlib.config.loaders.files import write_json_document

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cas_root',
    'write_cas_json',
]

# ============================================================================
# Public API
# ============================================================================


def cas_root(path: Optional[str] = None) -> Path:
    """Return the CAS root path.

    Args:
        path (Optional[str]): Optional override.

    Returns:
        Path: Path to CAS root.
    """
    if path:
        return Path(path)
    env_value = os.getenv(IR_CAS_ENV)
    if env_value:
        return Path(env_value)
    return Path(DEFAULT_IR_CAS_ROOT)


def write_cas_json(
    kind: str,
    payload: Mapping[str, object],
    *,
    root: Optional[str] = None,
) -> Mapping[str, object]:
    """Store a JSON payload in CAS and return metadata.

    Args:
        kind (str): CAS namespace (e.g., "pipeline-ir").
        payload (Mapping[str, object]): Canonical JSON payload.
        root (Optional[str]): Optional CAS root override.

    Returns:
        Mapping[str, object]: Mapping with `hash` and `path`.
    """
    text = dump_json_document(payload, indent=None, sort_keys=True)
    hash_value = compute_hash_text(text)
    digest = hash_value.split(':', 1)[1]
    cas_path = cas_root(root) / kind / f'{digest}.json'
    write_json_document(
        cas_path,
        payload,
        indent=None,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    return {'hash': hash_value, 'path': cas_path.as_posix()}
