"""Optional dependency observability helpers.

Responsibility: Emit optional dependency resolution events so observability stays consistent.
Usage: Use when optional resolution must trigger hooks.
Boundary: No optional import logic lives here.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.events.payloads import optional_event
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.hooks.core import get_global_hooks
from di_effect_core.optional.core import _OptionalResolveEvent
from di_effect_core.optional.core import optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'optional_with_hooks',
]

# ============================================================================
# Public API
# ============================================================================


def optional_with_hooks(
    name: str,
    spec: Optional[str] = None,
    *,
    import_path: Optional[str] = None,
) -> Any:
    """Create an optional proxy that emits hook events on resolution.

    Args:
        name (str): Package name to resolve.
        spec (Optional[str]): Optional version specifier string.
        import_path (Optional[str]): Optional import path override.

    Returns:
        Any: Optional proxy that emits resolution events.
    """

    def _emit(event: _OptionalResolveEvent) -> None:
        hooks = get_global_hooks()
        if not hooks.has_listeners():
            return
        context = build_hook_context(
            registry_version=0,
            graph_version=0,
            path=[],
            scope_name='optional',
        )
        hooks.emit_event(
            optional_event(
                'di.optional.resolve',
                package=event.name,
                spec=event.spec,
                status=event.status,
                version=event.version,
                error=event.error,
                context=context,
            )
        )

    return optional(
        name,
        spec,
        import_path=import_path,
        on_resolve=_emit,
    )
