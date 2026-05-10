"""File-backed checkpoint store.

Responsibility: Persist checkpoints to JSON files on local filesystems.
Usage: Import when checkpoint state should survive process restarts on disk.
Boundary: Local filesystem I/O only; no remote service access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.checkpoints.store import CheckpointStore
from di_effect_data.checkpoints.stores.validation import require_checkpoint_mapping
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping

# ============================================================================
# Public API
# ============================================================================


@frozen
class FileCheckpointStore(CheckpointStore):
    """File-backed checkpoint store."""

    _path: Path = field(converter=lambda path: Path(normalize_non_empty_str(path, field='path')))

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload from disk."""
        path = _resolve_checkpoint_path(self._path, key)
        if not path.exists():
            return None
        return load_json_mapping(path)

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload to disk."""
        payload = require_checkpoint_mapping(checkpoint, message='checkpoint must be a mapping')
        path = _resolve_checkpoint_path(self._path, key)
        write_json_mapping(path, payload, ensure_parent=True, sort_keys=True)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_checkpoint_path(root: Path, key: str) -> Path:
    """Resolve a checkpoint file path for one key."""
    normalized_key = normalize_non_empty_str(key, field='key')
    if root.suffix:
        return root
    safe = ''.join(ch if ch.isalnum() or ch in ('-', '_') else '_' for ch in normalized_key)
    return root / f'{safe}.json'
