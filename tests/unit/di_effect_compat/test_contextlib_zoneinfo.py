"""Tests for contextlib and zoneinfo compatibility branches."""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import importlib
import sys
import types

# ============================================================================
# Tests
# ============================================================================


def test_contextlib_import_branch(monkeypatch):
    module_name = 'di_effect_compat.contextlib'

    def _asynccontextmanager(func):
        return func

    @contextlib.contextmanager
    def _nullcontext(enter_result=None):
        yield enter_result

    monkeypatch.setattr(contextlib, 'asynccontextmanager', _asynccontextmanager, raising=False)
    monkeypatch.setattr(contextlib, 'nullcontext', _nullcontext, raising=False)
    sys.modules.pop(module_name, None)

    module = importlib.import_module(module_name)
    assert module.nullcontext is contextlib.nullcontext


def test_zoneinfo_import_branch(monkeypatch):
    module_name = 'di_effect_compat.zoneinfo'

    fake_zoneinfo = types.ModuleType('zoneinfo')
    fake_zoneinfo.ZoneInfo = object
    fake_zoneinfo.available_timezones = lambda: {'UTC'}

    monkeypatch.setitem(sys.modules, 'zoneinfo', fake_zoneinfo)
    sys.modules.pop(module_name, None)

    module = importlib.import_module(module_name)
    assert module.ZoneInfo is object
    assert module.available_timezones() == {'UTC'}
