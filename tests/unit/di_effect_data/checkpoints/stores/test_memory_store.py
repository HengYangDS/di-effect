"""Tests for the in-memory checkpoint store."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.checkpoints.stores.memory import MemoryCheckpointStore

# ============================================================================
# Tests
# ============================================================================


def test_memory_checkpoint_store_roundtrip() -> None:
    store = MemoryCheckpointStore()
    store.save('orders', {'last_source_seq': 1})
    assert store.load('orders') == {'last_source_seq': 1}


def test_memory_checkpoint_store_requires_mapping() -> None:
    store = MemoryCheckpointStore()
    with pytest.raises(TypeError):
        store.save('orders', ['bad'])
