"""Tests for HookManager."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.events import build_event
from di_effect_core.hooks import HookManager
from di_effect_core.hooks import hookimpl
from di_effect_core.keys import TypeKey
from di_effect_core.registry import Scope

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
