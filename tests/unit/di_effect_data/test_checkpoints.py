"""Tests for checkpoint stores."""

from pathlib import Path

import pytest

from di_effect_data.checkpoints import FileCheckpointStore
from di_effect_data.checkpoints import MemoryCheckpointStore
from di_effect_data.checkpoints import resolve_checkpoint_store


def test_memory_checkpoint_store_roundtrip():
    store = MemoryCheckpointStore()
    store.save('orders', {'last_source_seq': 1})
    assert store.load('orders') == {'last_source_seq': 1}


def test_file_checkpoint_store_roundtrip(tmp_path: Path):
    path = tmp_path / 'checkpoint.json'
    store = FileCheckpointStore(str(path))
    store.save('orders', {'last_source_seq': 2})
    assert store.load('orders') == {'last_source_seq': 2}


def test_file_checkpoint_store_directory(tmp_path: Path):
    store = FileCheckpointStore(str(tmp_path))
    store.save('orders:cdc', {'last_source_seq': 3})
    assert store.load('orders:cdc') == {'last_source_seq': 3}


def test_resolve_checkpoint_store_file(tmp_path: Path):
    path = tmp_path / 'checkpoint.json'
    store_type, store = resolve_checkpoint_store(
        {
            'checkpoint.store.type': 'file',
            'checkpoint.store.uri': str(path),
        }
    )
    assert store_type == 'file'
    store.save('orders', {'last_source_seq': 4})
    assert store.load('orders') == {'last_source_seq': 4}


def test_resolve_checkpoint_store_requires_uri():
    with pytest.raises(ValueError):
        resolve_checkpoint_store({'checkpoint.store.type': 'file'})
