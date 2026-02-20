"""Tests for HookManager."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_core.hooks.core as hooks_module
from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.events.envelope import build_event
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.scope import Scope

# ============================================================================
# Tests
# ============================================================================


def test_hook_manager_invokes_hooks():
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event):
            calls.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    hooks.emit_event(
        build_event(
            'di.resolve.start',
            payload={'dependency': TypeKey(int), 'scope': Scope.SINGLETON.value},
            context={'registry_version': 0, 'graph_version': 0},
        )
    )

    assert calls


def test_hook_specs_methods_are_noops():
    specs = hooks_module.HookSpecs()
    event = build_event('di.resolve.start')
    specs.on_event(event)
    specs.encode(obj={'ok': True}, obj_type=dict)


def test_hook_manager_missing_hook_is_noop():
    hooks = HookManager()
    hooks.emit_event(build_event('di.resolve.start'))
    hooks.call_hook('missing', value=1)
    assert hooks.call_hook_collect('does_not_exist') == []


def test_hook_manager_swallow_errors_and_collect():
    hooks = HookManager()

    class FailingPlugin:
        @hookimpl
        def on_event(self, event):
            raise RuntimeError('boom')

    class CollectingPlugin:
        @hookimpl
        def on_event(self, event):
            return 'ok'

    hooks.register(FailingPlugin())
    hooks.register(CollectingPlugin())
    hooks.emit_event(build_event('di.resolve.start'))
    results = hooks.call_hook_collect('on_event', event=build_event('di.resolve.end'))
    assert results == ['ok']

    hooks = HookManager()

    class FailingCollectPlugin:
        @hookimpl
        def on_event(self, event):
            raise RuntimeError('boom')

    hooks.register(FailingCollectPlugin())
    results = hooks.call_hook_collect('on_event', event=build_event('di.resolve.end'))
    assert results == []


def test_hook_manager_collect_fallback_path():
    import types

    hooks = HookManager()

    class NoHandler:
        pass

    class FailingPlugin:
        def encode(self, obj, obj_type):
            raise RuntimeError('boom')

    class NonePlugin:
        def encode(self, obj, obj_type):
            return None

    class Plugin:
        @hookimpl
        def encode(self, obj, obj_type):
            return {'ok': True}

    class DummyManager:
        def __init__(self, plugins):
            self.hook = types.SimpleNamespace(encode=object())
            self._plugins = plugins

        def get_plugins(self):
            return list(self._plugins)

    hooks.pm = DummyManager([NoHandler(), FailingPlugin(), NonePlugin(), Plugin()])
    results = hooks.call_hook_collect('encode', obj='x', obj_type=str)
    assert results == [{'ok': True}]


def test_hook_manager_sampler_controls_emission():
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event):
            calls.append(event.name)

    hooks = HookManager(sampler=lambda _event: False)
    hooks.register(Plugin())
    hooks.emit_event(build_event('di.resolve.start'))
    assert calls == []

    hooks.set_sampler(lambda _event: True)
    hooks.emit_event(build_event('di.resolve.start'))
    assert calls == ['di.resolve.start']

    def boom(_event):
        raise RuntimeError('boom')

    hooks.set_sampler(boom)
    hooks.emit_event(build_event('di.resolve.end'))


def test_hook_manager_has_listeners_sampler():
    hooks = HookManager(sampler=lambda _event: True)
    assert hooks.has_listeners() is True


def test_hook_manager_has_listeners_pm_failure():
    hooks = HookManager()

    class BrokenManager:
        def get_plugins(self):
            raise RuntimeError('boom')

    hooks.pm = BrokenManager()
    assert hooks.has_listeners() is True


def test_hook_manager_setup_and_teardown_called():
    calls = []

    class Plugin:
        def setup(self):
            calls.append('setup')

        def teardown(self):
            calls.append('teardown')

    hooks = HookManager()
    plugin = Plugin()
    hooks.register(plugin)
    hooks.unregister(plugin)
    assert calls == ['setup', 'teardown']


def test_hook_manager_unregisters_on_setup_failure():
    class Plugin:
        def setup(self):
            raise RuntimeError('boom')

    hooks = HookManager()
    plugin = Plugin()
    hooks.register(plugin)
    assert plugin not in hooks.pm.get_plugins()


def test_hook_manager_handler_isolation():
    calls = []

    class FailingPlugin:
        @hookimpl
        def on_event(self, event):
            raise RuntimeError('boom')

    class OKPlugin:
        @hookimpl
        def on_event(self, event):
            calls.append(event.name)

    hooks = HookManager()
    hooks.register(FailingPlugin())
    hooks.register(OKPlugin())
    hooks.emit_event(build_event('di.resolve.start'))
    assert calls == ['di.resolve.start']


def test_build_hook_context_includes_backend_info(monkeypatch):
    monkeypatch.setattr(hooks_module, 'map_backend_info', lambda: {'selected': 'pyrsistent'})
    monkeypatch.setattr(hooks_module, 'current_event_context', lambda: {'trace_id': 'abc'})
    context = hooks_module.build_hook_context(1, 2, ['root'], 'scope')
    assert context['backend.map']['selected'] == 'pyrsistent'
    assert context['trace_id'] == 'abc'


def test_get_global_hooks_initializes_once():
    original = hooks_module._GLOBAL_STATE.hooks
    hooks_module._GLOBAL_STATE.hooks = None
    try:
        first = hooks_module.get_global_hooks()
        second = hooks_module.get_global_hooks()
        assert first is second
    finally:
        hooks_module._GLOBAL_STATE.hooks = original


def test_validate_plugin_manifest_noop_when_missing():
    class Plugin:
        pass

    hooks_module._validate_plugin_manifest(Plugin())


def test_validate_plugin_manifest_raises_on_errors():
    class RaisingPlugin:
        def manifest(self):
            raise RuntimeError('boom')

    with pytest.raises(ContractError, match='raised an error'):
        hooks_module._validate_plugin_manifest(RaisingPlugin())

    class NonePlugin:
        def manifest(self):
            return None

    with pytest.raises(ContractError, match='must return'):
        hooks_module._validate_plugin_manifest(NonePlugin())


def test_validate_plugin_manifest_requires_type():
    class Manifest:
        name = 'demo'
        capabilities = ()
        events = ()
        schema_version = 1

    class Plugin:
        def manifest(self):
            return Manifest()

    with pytest.raises(ContractError, match='plugin_type or adapter_type'):
        hooks_module._validate_plugin_manifest(Plugin())


def test_validate_plugin_manifest_schema_and_sequences():
    class BadSchema:
        name = 'demo'
        plugin_type = 'cli'
        capabilities = ()
        events = ()
        schema_version = 0

    class Plugin:
        def __init__(self, manifest):
            self._manifest = manifest

        def manifest(self):
            return self._manifest

    with pytest.raises(ContractError, match='schema_version'):
        hooks_module._validate_plugin_manifest(Plugin(BadSchema()))

    class BadCaps:
        name = 'demo'
        plugin_type = 'cli'
        capabilities = 1
        events = ()
        schema_version = 1

    with pytest.raises(ContractError, match='sequence'):
        hooks_module._validate_plugin_manifest(Plugin(BadCaps()))

    class BadEvents:
        name = 'demo'
        adapter_type = 'cli'
        capabilities = ()
        events = ['']
        schema_version = 1

    with pytest.raises(ContractError, match='non-empty strings'):
        hooks_module._validate_plugin_manifest(Plugin(BadEvents()))


def test_validate_plugin_manifest_requires_non_empty_strings():
    class Manifest:
        name = ' '
        plugin_type = 'cli'
        capabilities = ()
        events = ()
        schema_version = EVENT_SCHEMA_VERSION

    class Plugin:
        def manifest(self):
            return Manifest()

    with pytest.raises(ContractError, match='non-empty string'):
        hooks_module._validate_plugin_manifest(Plugin())


def test_validate_plugin_manifest_schema_version_missing_is_allowed():
    class Manifest:
        name = 'demo'
        plugin_type = 'cli'
        capabilities = ()
        events = ()

    class Plugin:
        def manifest(self):
            return Manifest()

    hooks_module._validate_plugin_manifest(Plugin())


def test_validate_plugin_manifest_schema_version_mismatch():
    class Manifest:
        name = 'demo'
        plugin_type = 'cli'
        capabilities = ()
        events = ()
        schema_version = EVENT_SCHEMA_VERSION + 1

    class Plugin:
        def manifest(self):
            return Manifest()

    with pytest.raises(ContractError, match='schema_version mismatch'):
        hooks_module._validate_plugin_manifest(Plugin())


def test_validate_plugin_manifest_sequence_fields_optional():
    class Manifest:
        name = 'demo'
        plugin_type = 'cli'
        capabilities = None
        schema_version = EVENT_SCHEMA_VERSION

    class Plugin:
        def manifest(self):
            return Manifest()

    hooks_module._validate_plugin_manifest(Plugin())


def test_require_str_sequence_rejects_empty_items():
    class Manifest:
        events = ['']

    with pytest.raises(ContractError, match='non-empty strings'):
        hooks_module._require_str_sequence(Manifest(), 'events')


def test_require_str_sequence_accepts_valid_items():
    class Manifest:
        events = ['ok']

    hooks_module._require_str_sequence(Manifest(), 'events')
