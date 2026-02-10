"""Hooks and plugin system (ADR-027)."""

from typing import Any
from typing import Callable
from typing import List
from typing import Optional

import pluggy

from di_effect_compat.map_backend import map_backend_info
from di_effect_core.events import EventEnvelope
from di_effect_core.events import current_event_context

EventSampler = Callable[[EventEnvelope], bool]

hookspec = pluggy.HookspecMarker('di_effect_core')
hookimpl = pluggy.HookimplMarker('di_effect_core')


class HookSpecs:
    """Hook specifications for extensions."""

    @hookspec
    def on_event(self, event: EventEnvelope):
        pass

    @hookspec
    def encode(self, obj: Any, obj_type: type):
        pass


class HookManager:
    """Hook manager wrapper around Pluggy."""

    def __init__(self, sampler: Optional[EventSampler] = None) -> None:
        self.pm = pluggy.PluginManager('di_effect_core')
        self.pm.add_hookspecs(HookSpecs)
        self._sampler = sampler

    def register(self, plugin: Any) -> None:
        self.pm.register(plugin)

    def unregister(self, plugin: Any) -> None:
        self.pm.unregister(plugin)

    def call_hook(self, hook_name: str, **kwargs: Any) -> None:
        hook = getattr(self.pm.hook, hook_name, None)
        if hook is None:
            return
        try:
            hook(**kwargs)
        except Exception:
            return

    def call_hook_collect(self, hook_name: str, **kwargs: Any) -> list:
        hook = getattr(self.pm.hook, hook_name, None)
        if hook is None:
            return []

        hookimpls = getattr(hook, 'get_hookimpls', None)
        results = []
        if callable(hookimpls):
            for impl in hook.get_hookimpls():
                try:
                    result = impl.function(**kwargs)
                except Exception:
                    continue
                if result is not None:
                    results.append(result)
            return results

        for plugin in list(self.pm.get_plugins()):
            handler = getattr(plugin, hook_name, None)
            if handler is None:
                continue
            try:
                result = handler(**kwargs)
            except Exception:
                continue
            if result is not None:
                results.append(result)
        return results

    def emit_event(self, event: EventEnvelope) -> None:
        """Emit a standardized event envelope."""
        if self._sampler is not None:
            try:
                if not self._sampler(event):
                    return
            except Exception:
                return
        self.call_hook('on_event', event=event)

    def has_listeners(self) -> bool:
        if self._sampler is not None:
            return True
        try:
            return bool(self.pm.get_plugins())
        except Exception:
            return True

    def set_sampler(self, sampler: Optional[EventSampler]) -> None:
        """Update the event sampling policy."""
        self._sampler = sampler


class _GlobalHooksState:
    __slots__ = ('hooks',)

    def __init__(self) -> None:
        self.hooks: Optional[HookManager] = None


_GLOBAL_STATE = _GlobalHooksState()


def get_global_hooks() -> HookManager:
    if _GLOBAL_STATE.hooks is None:
        _GLOBAL_STATE.hooks = HookManager()
    return _GLOBAL_STATE.hooks


def build_hook_context(
    registry_version: int,
    graph_version: int,
    path: List[Any],
    scope_name: str,
) -> dict:
    context = {
        'registry_version': registry_version,
        'graph_version': graph_version,
        'path': path,
        'scope_name': scope_name,
        'backend.map': map_backend_info(),
    }
    context.update(current_event_context())
    return context


__all__ = [
    'hookspec',
    'hookimpl',
    'HookSpecs',
    'HookManager',
    'get_global_hooks',
    'build_hook_context',
    'EventSampler',
]
