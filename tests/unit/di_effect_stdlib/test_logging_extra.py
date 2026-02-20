"""Tests for additional logging paths."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib.util

import pytest

import di_effect_stdlib.logging._shared as logging_shared
import di_effect_stdlib.logging.core as logging_core
import di_effect_stdlib.logging.processors as logging_processors
from di_effect_stdlib.context import scoped_context

# ============================================================================
# Tests
# ============================================================================


def test_add_system_metadata_with_and_without_correlation_id():
    with scoped_context(correlation_id=None):
        base = logging_processors.add_system_metadata(None, 'info', {})
    assert 'correlation_id' not in base

    with scoped_context(correlation_id='cid-123'):
        event = logging_processors.add_system_metadata(None, 'info', {})
        assert event['correlation_id'] == 'cid-123'


def test_configure_requires_structlog(monkeypatch):
    class MissingStructlog:
        available = False

        def require(self, _name):
            raise RuntimeError('missing')

    monkeypatch.setattr(logging_core, '_STRUCTLOG', MissingStructlog())
    with pytest.raises(RuntimeError):
        logging_core.configure()


def test_system_helpers_fallback(monkeypatch):
    logging_shared._get_node_name.cache_clear()
    monkeypatch.setattr(logging_shared.platform, 'node', lambda: (_ for _ in ()).throw(OSError()))
    assert logging_shared._get_node_name() == 'unknown'
    logging_shared._get_node_name.cache_clear()

    thread_id, thread_name = logging_shared._get_thread_info()
    assert isinstance(thread_id, int)
    assert isinstance(thread_name, str)
    assert isinstance(logging_shared._get_current_pid(), int)


def test_logging_processors_typing_fallback(monkeypatch):
    path = importlib.util.find_spec('di_effect_stdlib.logging.processors').origin
    original_import = builtins.__import__

    def _import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == 'structlog.typing':
            raise ImportError('missing structlog.typing')
        return original_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, '__import__', _import)

    spec = importlib.util.spec_from_file_location('processors_missing', path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    assert 'typing.Callable' in str(module.Processor)
