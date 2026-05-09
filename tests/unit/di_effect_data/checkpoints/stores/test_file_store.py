"""Tests for the file checkpoint store."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_data.checkpoints.stores.file import FileCheckpointStore

# ============================================================================
# Tests
# ============================================================================


def test_file_checkpoint_store_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / 'checkpoint.json'
    store = FileCheckpointStore(str(path))
    store.save('orders', {'last_source_seq': 2})
    assert store.load('orders') == {'last_source_seq': 2}


def test_file_checkpoint_store_missing_file_returns_none(tmp_path: Path) -> None:
    path = tmp_path / 'missing.json'
    store = FileCheckpointStore(str(path))
    assert store.load('orders') is None


def test_file_checkpoint_store_save_requires_mapping(tmp_path: Path) -> None:
    path = tmp_path / 'checkpoint.json'
    store = FileCheckpointStore(str(path))
    with pytest.raises(TypeError):
        store.save('orders', ['bad'])


def test_file_checkpoint_store_directory(tmp_path: Path) -> None:
    store = FileCheckpointStore(str(tmp_path))
    store.save('orders:cdc', {'last_source_seq': 3})
    assert store.load('orders:cdc') == {'last_source_seq': 3}


def test_file_checkpoint_store_rejects_non_mapping(tmp_path: Path) -> None:
    path = tmp_path / 'bad.json'
    path.write_text('[1, 2, 3]', encoding='utf-8')
    store = FileCheckpointStore(str(path))
    with pytest.raises(TypeError):
        store.load('orders')
