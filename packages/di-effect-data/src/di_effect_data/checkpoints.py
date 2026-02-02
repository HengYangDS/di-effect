"""Checkpoint storage helpers for CDC and backfill workflows."""

import json
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.normalize import normalize_non_empty_str


class CheckpointStore:
    """Abstract checkpoint store interface."""

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        raise NotImplementedError

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        raise NotImplementedError


class MemoryCheckpointStore(CheckpointStore):
    """In-memory checkpoint store for tests and local runs."""

    def __init__(self) -> None:
        self._items: Dict[str, Mapping[str, object]] = {}

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        return self._items.get(normalize_non_empty_str(key, field='key'))

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        if not isinstance(checkpoint, Mapping):
            raise TypeError('checkpoint must be a mapping')
        self._items[normalize_non_empty_str(key, field='key')] = dict(checkpoint)


class FileCheckpointStore(CheckpointStore):
    """File-backed checkpoint store."""

    def __init__(self, path: str) -> None:
        self._path = Path(normalize_non_empty_str(path, field='path'))

    def _resolve_path(self, key: str) -> Path:
        key = normalize_non_empty_str(key, field='key')
        if self._path.suffix:
            return self._path
        safe = ''.join(ch if ch.isalnum() or ch in ('-', '_') else '_' for ch in key)
        return self._path / f'{safe}.json'

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        path = self._resolve_path(key)
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(payload, Mapping):
            raise TypeError('checkpoint file must contain a mapping')
        return payload

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        if not isinstance(checkpoint, Mapping):
            raise TypeError('checkpoint must be a mapping')
        path = self._resolve_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(checkpoint, indent=2, sort_keys=True), encoding='utf-8')


def resolve_checkpoint_store(
    metadata: Mapping[str, object],
    *,
    default_type: str = 'file',
) -> Tuple[str, CheckpointStore]:
    """Resolve a checkpoint store based on metadata."""
    store_type = str(metadata.get('checkpoint.store.type') or default_type)
    store_uri = metadata.get('checkpoint.store.uri')
    if store_type in ('file', 'object'):
        if not store_uri:
            raise ValueError('checkpoint.store.uri is required for file/object stores')
        return store_type, FileCheckpointStore(str(store_uri))
    raise ValueError(f'unsupported checkpoint store: {store_type}')


__all__ = [
    'CheckpointStore',
    'FileCheckpointStore',
    'MemoryCheckpointStore',
    'resolve_checkpoint_store',
]
