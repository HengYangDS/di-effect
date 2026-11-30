"""Content-addressable storage helpers for IR artifacts.

Responsibility: Store and locate IR artifacts by hash.
Usage: Use for local CAS storage of IR payloads.
Boundary: Local filesystem only; no remote backends.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from pathlib import Path

from di_effect_data.artifacts.code.hashing import compute_hash_text
from di_effect_data.ir.storage.constants import DEFAULT_IR_CAS_ROOT
from di_effect_data.ir.storage.constants import IR_CAS_ENV
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document

# ============================================================================
# Public API
# ============================================================================


def cas_root(path: str | None = None) -> Path:
    """Return the CAS root path."""
    if path:
        return Path(path)
    env_value = os.getenv(IR_CAS_ENV)
    if env_value:
        return Path(env_value)
    return Path(DEFAULT_IR_CAS_ROOT)


def cas_hash(payload: Mapping[str, object]) -> str:
    """Return the hash under which CAS stores a JSON payload."""
    return compute_hash_text(dump_json_document(payload, indent=None, sort_keys=True))


def write_cas_json(
    kind: str,
    payload: Mapping[str, object],
    *,
    root: str | None = None,
) -> Mapping[str, object]:
    """Store a JSON payload in CAS and return metadata."""
    hash_value = cas_hash(payload)
    digest = hash_value.split(":", 1)[1]
    cas_path = cas_root(root) / kind / f"{digest}.json"
    write_json_document(
        cas_path,
        payload,
        indent=None,
        sort_keys=True,
        encoding="utf-8",
        ensure_parent=True,
    )
    return {"hash": hash_value, "path": cas_path.as_posix()}
