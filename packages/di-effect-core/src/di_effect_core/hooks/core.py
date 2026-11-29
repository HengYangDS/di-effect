"""Hook system for extensibility.

Responsibility: Register and invoke extension hooks so extensions stay centralized.
Usage: Use to extend behavior via hook callbacks.
Boundary: No plugin discovery or IO.
"""

# ============================================================================
# Imports
# ============================================================================

import logging
from collections.abc import Callable
from collections.abc import Generator
from contextlib import contextmanager

import pluggy

from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.events.context import current_event_context
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.runtime.maps.backend import map_backend_info

# ============================================================================
# Types and Constants
# ============================================================================

EventSampler = Callable[[EventEnvelope], bool]
hookspec = pluggy.HookspecMarker("di_effect_core")
hookimpl = pluggy.HookimplMarker("di_effect_core")

# ============================================================================
# Public API
# ============================================================================


class HookSpecs:
    """Hook specifications for extensions."""

    @hookspec
    def on_event(self, event: EventEnvelope) -> None:
        """Handle emitted events."""
        _ = event


class HookManager:
    """Hook manager wrapper around Pluggy."""

    def __init__(self, sampler: EventSampler | None = None) -> None:
        """Initialize the hook manager."""
        self.pm = pluggy.PluginManager("di_effect_core")
        self.pm.add_hookspecs(HookSpecs)
        self._sampler = sampler

    def register(self, plugin: object) -> None:
        """Register a plugin after validating its manifest."""
        _validate_plugin_manifest(plugin)
        self.pm.register(plugin)
        if not self._safe_plugin_call(plugin, "setup"):
            self.pm.unregister(plugin)

    def unregister(self, plugin: object) -> None:
        """Unregister a plugin and invoke teardown when available."""
        self._safe_plugin_call(plugin, "teardown")
        self.pm.unregister(plugin)

    def call_hook(self, hook_name: str, **kwargs: object) -> None:
        """Call a hook on all registered handlers."""
        for handler in self._iter_hook_handlers(hook_name):
            name = getattr(handler, "__qualname__", hook_name)
            with contained("Hook handler %s for %s", name, hook_name):
                handler(**kwargs)

    def emit_event(self, event: EventEnvelope) -> None:
        """Emit a standardized event envelope."""
        if self._sampler is not None:
            keep = False
            with contained("Event sampler"):
                keep = self._sampler(event)
            if not keep:
                return
        self.call_hook("on_event", event=event)

    def has_listeners(self) -> bool:
        """Return True when hooks should be emitted."""
        return self._sampler is not None or bool(self.pm.get_plugins())

    def set_sampler(self, sampler: EventSampler | None) -> None:
        """Update the event sampling policy."""
        self._sampler = sampler

    def _iter_hook_handlers(self, hook_name: str) -> list:
        """Return iter hook handlers."""
        hook = getattr(self.pm.hook, hook_name, None)
        if hook is None:
            return []
        hookimpls = getattr(hook, "get_hookimpls", None)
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
        with contained("Plugin %s.%s()", type(plugin).__qualname__, method_name):
            handler()
            return True
        return False


@contextmanager
def contained(action: str, *args: object) -> Generator[None]:
    """Contain an ``Exception`` raised by code run for a plugin, and log it once.

    The failure is logged at warning level with its traceback, since a plugin lost what it was
    given; anything that is a ``BaseException`` and not an ``Exception``, such as a cancellation,
    passes. ``action`` names what ran, as a %-format of ``args`` that logging builds only on a
    failure, so a format that does not match its arguments cannot lose the failure.
    """
    try:
        yield
    except Exception:
        message = f"{action} raised an exception; it was contained"
        _logger.warning(message, *args, exc_info=True)


def build_hook_context(
    registry_version: int,
    graph_version: int,
    path: list[object],
    scope_name: str,
    *,
    backend_info: dict[str, object] | None = None,
) -> dict[str, object]:
    """Build the shared hook context payload."""
    backend = dict(backend_info) if backend_info is not None else map_backend_info()
    context: dict[str, object] = {
        "registry_version": registry_version,
        "graph_version": graph_version,
        "path": path,
        "scope_name": scope_name,
        "backend.map": backend,
    }
    context.update(current_event_context())
    return context


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_plugin_manifest(plugin: object) -> None:
    """Validate plugin manifest."""
    manifest_fn = getattr(plugin, "manifest", None)
    if not callable(manifest_fn):
        return
    try:
        manifest = manifest_fn()
    except Exception as exc:
        raise ContractError(f"Plugin manifest() raised an error: {exc}") from exc
    if manifest is None:
        raise ContractError("Plugin manifest() must return a manifest object")
    _require_non_empty_str(manifest, "name")
    if hasattr(manifest, "plugin_type"):
        _require_non_empty_str(manifest, "plugin_type")
    elif hasattr(manifest, "adapter_type"):
        _require_non_empty_str(manifest, "adapter_type")
    else:
        raise ContractError("Plugin manifest must define plugin_type or adapter_type")
    _require_schema_version(manifest)
    _require_str_sequence(manifest, "capabilities")
    _require_str_sequence(manifest, "events")


def _require_non_empty_str(manifest: object, field: str) -> None:
    """Require non empty str."""
    value = getattr(manifest, field, None)
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"Plugin manifest {field} must be a non-empty string")


def _require_schema_version(manifest: object) -> None:
    """Require schema version."""
    if not hasattr(manifest, "schema_version"):
        return
    value = getattr(manifest, "schema_version", None)
    if not isinstance(value, int) or value < 1:
        raise ContractError("Plugin manifest schema_version must be a positive integer")
    if value != EVENT_SCHEMA_VERSION:
        raise ContractError("Plugin manifest schema_version mismatch")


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
        raise ContractError(f"Plugin manifest {field} must be a sequence") from exc
    for item in items:
        if not isinstance(item, str) or not item.strip():
            raise ContractError(f"Plugin manifest {field} entries must be non-empty strings")


# ============================================================================
# Module State
# ============================================================================

_logger = logging.getLogger(__name__)
