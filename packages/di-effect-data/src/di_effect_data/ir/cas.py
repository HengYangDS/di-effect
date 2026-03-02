"""Content-addressable storage helpers for IR artifacts.

Responsibility: Store and locate IR artifacts by hash.
Usage: Use for local CAS storage of IR payloads.
Boundary: Local filesystem only; no remote backends.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_data.ir.constants import DEFAULT_IR_CAS_ROOT
from di_effect_data.ir.constants import IR_CAS_ENV
from di_effect_data.script_registry import compute_hash_text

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
    text = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    hash_value = compute_hash_text(text)
    digest = hash_value.split(':', 1)[1]
    cas_path = cas_root(root) / kind / f'{digest}.json'
    cas_path.parent.mkdir(parents=True, exist_ok=True)
    cas_path.write_text(text + '\n', encoding='utf-8')
    return {'hash': hash_value, 'path': cas_path.as_posix()}
