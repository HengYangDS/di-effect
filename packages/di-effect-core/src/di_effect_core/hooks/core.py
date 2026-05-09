"""Hook system for extensibility.

Responsibility: Register and invoke extension hooks so extensions stay centralized.
Usage: Use to extend behavior via hook callbacks.
Boundary: No plugin discovery or IO.
"""

# ============================================================================
# Imports
# ============================================================================

import logging
import threading
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

import pluggy

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import map_backend_info
from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.events.context import current_event_context
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.configuration.violation import ContractError

# ============================================================================
# Types and Constants
# ============================================================================

EventSampler = Callable[[EventEnvelope], bool]
hookspec = pluggy.HookspecMarker('di_effect_core')
hookimpl = pluggy.HookimplMarker('di_effect_core')
# Plugin/adapter boundary: narrower than DEFAULT_SAFE_EXCEPTIONS because hook
# handlers must not swallow OSError/ArithmeticError from business logic.
_HOOK_HANDLER_EXCEPTIONS = (
    AttributeError,
    KeyError,
    LookupError,
    RuntimeError,
    TypeError,
    ValueError,
)
_HOOK_PLUGIN_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


class HookSpecs:
    """Hook specifications for extensions."""

    @hookspec
    def on_event(self, event: EventEnvelope) -> None:
        """Handle emitted events."""
        _ = event

    @hookspec
    def encode(self, obj: object, obj_type: type) -> None:
        """Encode an object into a JSON-safe representation."""
        _ = (obj, obj_type)


class HookManager:
    """Hook manager wrapper around Pluggy."""

    def __init__(self, sampler: Optional[EventSampler] = None) -> None:
        """Initialize the hook manager."""
        self.pm = pluggy.PluginManager('di_effect_core')
        self.pm.add_hookspecs(HookSpecs)
        self._sampler = sampler

    def register(self, plugin: object) -> None:
        """Register a plugin after validating its manifest."""
        _validate_plugin_manifest(plugin)
        self.pm.register(plugin)
        if not self._safe_plugin_call(plugin, 'setup'):
            self.pm.unregister(plugin)

    def unregister(self, plugin: object) -> None:
        """Unregister a plugin and invoke teardown when available."""
        self._safe_plugin_call(plugin, 'teardown')
        self.pm.unregister(plugin)

    def call_hook(self, hook_name: str, **kwargs: object) -> None:
        """Call a hook on all registered handlers."""
        for handler in self._iter_hook_handlers(hook_name):
            try:
                handler(**kwargs)
            except _HOOK_HANDLER_EXCEPTIONS:
                _logger.debug(
                    'Hook handler %s.%s raised an exception',
                    hook_name,
                    getattr(handler, '__name__', handler),
                    exc_info=True,
                )
                continue

    def call_hook_collect(self, hook_name: str, **kwargs: object) -> list:
        """Call a hook and collect non-None results."""
        results = []
        for handler in self._iter_hook_handlers(hook_name):
            try:
                result = handler(**kwargs)
            except _HOOK_HANDLER_EXCEPTIONS:
                _logger.debug(
                    'Hook handler %s.%s raised an exception',
                    hook_name,
                    getattr(handler, '__name__', handler),
                    exc_info=True,
                )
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
            except _HOOK_HANDLER_EXCEPTIONS:
                _logger.debug('Event sampler raised an exception', exc_info=True)
                return
        self.call_hook('on_event', event=event)

    def has_listeners(self) -> bool:
        """Return True when hooks should be emitted."""
        if self._sampler is not None:
            return True
        try:
            return bool(self.pm.get_plugins())
        except _HOOK_PLUGIN_EXCEPTIONS:
            return True

    def set_sampler(self, sampler: Optional[EventSampler]) -> None:
        """Update the event sampling policy."""
        self._sampler = sampler

    def _iter_hook_handlers(self, hook_name: str) -> list:
        """Return iter hook handlers."""
        hook = getattr(self.pm.hook, hook_name, None)
        if hook is None:
            return []
        hookimpls = getattr(hook, 'get_hookimpls', None)
        if callable(hookimpls):
            return [impl.function for impl in hook.get_hookimpls()]
        handlers = []
        for plugin in list(self.pm.get_plugins()):
            handler = getattr(plugin, hook_name, None)
            if handler is None:
                continue
            handlers.append(handler)
        return handlers

    @staticmethod
    def _safe_plugin_call(plugin: object, method_name: str) -> bool:
        """Return safe plugin call."""
        handler = getattr(plugin, method_name, None)
        if not callable(handler):
            return True
        try:
            handler()
        except _HOOK_PLUGIN_EXCEPTIONS:
            _logger.debug(
                'Plugin %s.%s() raised an exception',
                type(plugin).__name__,
                method_name,
                exc_info=True,
            )
            return False
        return True


def get_global_hooks() -> HookManager:
    """Return the process-global hook manager."""
    if _GLOBAL_STATE.hooks is not None:
        return _GLOBAL_STATE.hooks
    with _GLOBAL_HOOKS_LOCK:
        if _GLOBAL_STATE.hooks is None:
            _GLOBAL_STATE.hooks = HookManager()
        return _GLOBAL_STATE.hooks


def build_hook_context(
    registry_version: int,
    graph_version: int,
    path: List[object],
    scope_name: str,
    *,
    backend_info: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Build the shared hook context payload."""
    backend = dict(backend_info) if backend_info is not None else map_backend_info()
    context: Dict[str, object] = {
        'registry_version': registry_version,
        'graph_version': graph_version,
        'path': path,
        'scope_name': scope_name,
        'backend.map': backend,
    }
    context.update(current_event_context())
    return context


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_plugin_manifest(plugin: object) -> None:
    """Validate plugin manifest."""
    manifest_fn = getattr(plugin, 'manifest', None)
    if not callable(manifest_fn):
        return
    try:
        manifest = manifest_fn()
    except _HOOK_PLUGIN_EXCEPTIONS as exc:
        raise ContractError(f'Plugin manifest() raised an error: {exc}') from exc
    if manifest is None:
        raise ContractError('Plugin manifest() must return a manifest object')
    _require_non_empty_str(manifest, 'name')
    if hasattr(manifest, 'plugin_type'):
        _require_non_empty_str(manifest, 'plugin_type')
    elif hasattr(manifest, 'adapter_type'):
        _require_non_empty_str(manifest, 'adapter_type')
    else:
        raise ContractError('Plugin manifest must define plugin_type or adapter_type')
    _require_schema_version(manifest)
    _require_str_sequence(manifest, 'capabilities')
    _require_str_sequence(manifest, 'events')


def _require_non_empty_str(manifest: object, field: str) -> None:
    """Require non empty str."""
    value = getattr(manifest, field, None)
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f'Plugin manifest {field} must be a non-empty string')


def _require_schema_version(manifest: object) -> None:
    """Require schema version."""
    if not hasattr(manifest, 'schema_version'):
        return
    value = getattr(manifest, 'schema_version', None)
    if not isinstance(value, int) or value < 1:
        raise ContractError('Plugin manifest schema_version must be a positive integer')
    if value != EVENT_SCHEMA_VERSION:
        raise ContractError('Plugin manifest schema_version mismatch')


def _require_str_sequence(manifest: object, field: str) -> None:
    """Require str sequence."""
    if not hasattr(manifest, field):
        return
    value = getattr(manifest, field, None)
    if value is None:
        return
    try:
        items = tuple(value)
    except TypeError as exc:
        raise ContractError(f'Plugin manifest {field} must be a sequence') from exc
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise ContractError(f'Plugin manifest {field} entries must be non-empty strings')


@attrs.mutable
class _GlobalHooksState:
    hooks: Optional[HookManager] = None


# ============================================================================
# Module State
# ============================================================================

_logger = logging.getLogger(__name__)
_GLOBAL_HOOKS_LOCK = threading.Lock()
_GLOBAL_STATE = _GlobalHooksState()
