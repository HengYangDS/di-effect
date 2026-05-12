"""Tests for serde hooks."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

import di_effect_core.optional.hooks as optional_hooks
import di_effect_core.serde.core as serde_module
import di_effect_core.serde.hooks as serde_hooks
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import get_global_hooks
from di_effect_core.hooks.core import hookimpl
from di_effect_core.optional.hooks import optional_with_hooks
from di_effect_core.serde.core import safe_encode
from di_effect_core.serde.hooks import safe_encode_with_hooks

# ============================================================================
# Private Helpers
# ============================================================================


class _Sentinel:
    def __repr__(self) -> str:
        return 'sentinel'


# ============================================================================
# Tests
# ============================================================================


def test_safe_encode_hook_override() -> None:
    hooks = get_global_hooks()
    calls = []

    class Plugin:
        @hookimpl
        def encode(self, obj: object, obj_type: object) -> object:
            if isinstance(obj, _Sentinel):
                calls.append(obj_type)
                return {'hooked': True}
            return None

    plugin = Plugin()
    hooks.register(plugin)
    try:
        encoded = safe_encode_with_hooks(_Sentinel())
        assert encoded == {'hooked': True}
        assert calls
    finally:
        hooks.unregister(plugin)


def test_safe_encode_with_hooks_no_listeners(monkeypatch: pytest.MonkeyPatch) -> None:
    class NoHooks:
        def has_listeners(self) -> bool:
            return False

    def get_hooks() -> object:
        return NoHooks()

    monkeypatch.setattr(serde_hooks, 'get_global_hooks', get_hooks)
    assert safe_encode_with_hooks(_Sentinel()) == 'sentinel'


def test_safe_encode_with_hooks_no_results(monkeypatch: pytest.MonkeyPatch) -> None:
    class Hooks:
        def has_listeners(self) -> bool:
            return True

        def call_hook_collect(self, _name: object, **_kwargs: object) -> object:
            return [None]

    def get_hooks() -> object:
        return Hooks()

    monkeypatch.setattr(serde_hooks, 'get_global_hooks', get_hooks)
    monkeypatch.setattr(serde_hooks, 'safe_encode', lambda *_args, **_kwargs: 'fallback')
    assert safe_encode_with_hooks(_Sentinel()) == 'fallback'


def test_safe_encode_never_raises_on_encoder_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_obj: object, _seen: object = None, _max_collection_size: object = None) -> NoReturn:
        raise RuntimeError('boom')

    monkeypatch.setattr(serde_module._safe_encode_dispatcher, 'dispatch', lambda _t: boom)
    assert safe_encode(_Sentinel()) == 'sentinel'


def test_safe_json_encoder_with_hooks_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(_obj: object) -> NoReturn:
        raise TypeError('boom')

    monkeypatch.setattr(serde_hooks, 'safe_encode_with_hooks', boom)
    encoder = serde_hooks.SafeJSONEncoderWithHooks()
    assert encoder.default(_Sentinel()) == 'sentinel'


def test_safe_fallback_handles_bad_repr() -> None:
    class BadRepr:
        def __repr__(self) -> str:
            raise RuntimeError('boom')

    value = serde_module._safe_fallback(BadRepr())
    assert 'Unrepresentable' in value
    assert 'BadRepr' in value


def test_safe_fallback_handles_unreadable_type_name() -> None:
    class BrokenMeta(type):
        def __getattribute__(cls, name: object) -> object:
            if name == '__name__':
                raise RuntimeError('boom')
            return super().__getattribute__(name)

    class BadType(metaclass=BrokenMeta):
        def __repr__(self) -> str:
            raise RuntimeError('boom')

    value = serde_module._safe_fallback(BadType())
    assert 'Unrepresentable' in value
    assert 'UnknownType' in value


def test_optional_dependency_hook_context() -> None:
    hooks = get_global_hooks()
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            if event.name == 'di.optional.resolve':
                calls.append(event)

    plugin = Plugin()
    hooks.register(plugin)
    try:
        missing = optional_with_hooks('di_effect_definitely_missing_pkg_12345')
        _ = missing.available
        assert calls
        event = calls[-1]
        payload = event.payload
        context = event.context
        assert payload.get('status') in ('missing', 'error', 'version_mismatch', 'available')
        assert 'registry_version' in context
        assert 'graph_version' in context
        assert 'path' in context
        assert context.get('scope_name') == 'optional'
    finally:
        hooks.unregister(plugin)


def test_optional_with_hooks_no_listeners(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    class NoHooks:
        def has_listeners(self) -> bool:
            return False

        def emit_event(self, _event: object) -> None:
            calls.append(True)

    def get_hooks() -> object:
        return NoHooks()

    monkeypatch.setattr(optional_hooks, 'get_global_hooks', get_hooks)
    opt = optional_hooks.optional_with_hooks('json')
    assert opt.available is True
    assert calls == []
