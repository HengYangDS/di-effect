"""File-backed checkpoint store.

Responsibility: Persist checkpoints to JSON files on local filesystems.
Usage: Import when checkpoint state should survive process restarts on disk.
Boundary: Local filesystem I/O only; no remote service access.
"""

# ============================================================================
# Imports
# ============================================================================

import fcntl
import os
import tempfile
from collections.abc import Generator
from collections.abc import Mapping
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

from attrs import field
from attrs import frozen

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.checkpoints.store import CheckpointStore
from di_effect_data.checkpoints.stores.validation import require_checkpoint_mapping
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping

# ============================================================================
# Public API
# ============================================================================


@frozen
class FileCheckpointStore(CheckpointStore):
    """File-backed checkpoint store."""

    _path: Path = field(converter=lambda path: Path(normalize_non_empty_str(path, field="path")))

    def load(self, key: str) -> Mapping[str, object] | None:
        """Load a checkpoint payload from disk."""
        normalized_key = normalize_non_empty_str(key, field="key")
        if self._path.suffix:
            if not self._path.exists():
                return None
            entries = load_json_mapping(self._path)
            payload = entries.get(normalized_key)
            if payload is None:
                return None
            return require_checkpoint_mapping(payload, message="checkpoint must be a mapping")
        path = _key_path(self._path, normalized_key)
        if not path.exists():
            return None
        return load_json_mapping(path)

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload to disk."""
        payload = require_checkpoint_mapping(checkpoint, message="checkpoint must be a mapping")
        normalized_key = normalize_non_empty_str(key, field="key")
        if self._path.suffix:
            with _exclusive_lock(self._path) as entries:
                entries[normalized_key] = dict(payload)
                _write_atomic(self._path, entries)
            return
        _write_atomic(_key_path(self._path, normalized_key), payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _key_path(root: Path, key: str) -> Path:
    """Return the checkpoint file path for one key in a directory store."""
    return root / f"{quote(key, safe='')}.json"


@contextmanager
def _exclusive_lock(path: Path) -> Generator[dict[str, object]]:
    """Lock the store's directory across processes and yield its loaded entries."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(str(path.parent), os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        try:
            yield dict(load_json_mapping(path)) if path.exists() else {}
        finally:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
    finally:
        os.close(descriptor)


def _write_atomic(path: Path, payload: Mapping[str, object]) -> None:
    """Write one JSON mapping through a same-directory temporary file and replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = dump_json_mapping(payload, indent=2, ensure_ascii=True, sort_keys=True) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_path.replace(path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise
