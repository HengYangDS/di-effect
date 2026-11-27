"""Tests for the IO runtime registry manager."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Tests
# ============================================================================


def test_io_manager_requires_source_type() -> None:
    manager = IOManager()
    with pytest.raises(ValueError):
        manager.read({})


def test_io_manager_requires_sink_type() -> None:
    manager = IOManager()
    with pytest.raises(ValueError):
        manager.write({}, [])


def test_io_manager_missing_handlers() -> None:
    manager = IOManager()
    with pytest.raises(KeyError):
        manager.read({"source.type": "missing"})
    with pytest.raises(KeyError):
        manager.write({"sink.type": "missing"}, [])
