"""Scope helpers for injector context.

Responsibility: Provide scope context utilities for injector so call sites stay consistent.
Usage: Use when managing scope lifetimes in injector.
Boundary: No scope definitions; see core scope module.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional

from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.payloads import scope_event
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope._shared import _build_scope_stats
from di_effect_core.scope.context import SCOPE_MISSING
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


@contextmanager
def _scope_context(
    hooks: HookManager,
    registry_version: int,
    graph_version: int,
    *,
    backend_info: Optional[dict] = None,
    **bindings: Any,
) -> Iterator[Any]:
    """Return scope context.

    Args:
        hooks (HookManager): Input hooks.
        registry_version (int): Input registry version.
        graph_version (int): Input graph version.
        backend_info (Optional[dict]): Input backend info.
        **bindings (Any): Input bindings.

    Yields:
        Any: Computed result.
    """
    with _scope_context_base(
        hooks,
        registry_version,
        graph_version,
        scope_name='request',
        enter_scope=ScopeManager.enter_scope,
        backend_info=backend_info,
        bindings=bindings,
    ) as scope_context:
        yield scope_context


@contextmanager
def _session_context(
    hooks: HookManager,
    registry_version: int,
    graph_version: int,
    *,
    backend_info: Optional[dict] = None,
    **bindings: Any,
) -> Iterator[Any]:
    """Return session context.

    Args:
        hooks (HookManager): Input hooks.
        registry_version (int): Input registry version.
        graph_version (int): Input graph version.
        backend_info (Optional[dict]): Input backend info.
        **bindings (Any): Input bindings.

    Yields:
        Any: Computed result.
    """
    with _scope_context_base(
        hooks,
        registry_version,
        graph_version,
        scope_name='session',
        enter_scope=ScopeManager.enter_session,
        backend_info=backend_info,
        bindings=bindings,
    ) as scope_context:
        yield scope_context


@contextmanager
def _scope_context_base(
    hooks: HookManager,
    registry_version: int,
    graph_version: int,
    *,
    scope_name: str,
    enter_scope: Callable[..., Any],
    backend_info: Optional[dict],
    bindings: Mapping[str, Any],
) -> Iterator[Any]:
    """Return scope context base.

    Args:
        hooks (HookManager): Input hooks.
        registry_version (int): Input registry version.
        graph_version (int): Input graph version.
        scope_name (str): Input scope name.
        enter_scope (Callable[..., Any]): Input enter scope.
        backend_info (Optional[dict]): Input backend info.
        bindings (Mapping[str, Any]): Input bindings.

    Yields:
        Any: Computed result.
    """
    scope_id = new_scope_id()
    with event_context(scope_id=scope_id):
        context = build_hook_context(
            registry_version,
            graph_version,
            [],
            scope_name,
            backend_info=backend_info,
        )
        hooks.emit_event(
            scope_event(
                'di.scope.enter',
                scope_name,
                context,
                bindings=bindings,
            )
        )
        start = time.perf_counter()
        with enter_scope(**bindings) as scope_context:
            try:
                yield scope_context
            finally:
                stats = _build_scope_stats(
                    _scope_context_for_stats(scope_context),
                    start_time=start,
                    bindings=bindings,
                )
                hooks.emit_event(
                    scope_event(
                        'di.scope.exit',
                        scope_name,
                        context,
                        stats=stats,
                    )
                )


def _is_cached(scope: ScopeManager, key: DepKey, reg: Optional[Registration]) -> bool:
    """Return whether the dependency is cached in the scope.

    Args:
        scope (ScopeManager): Input scope.
        key (DepKey): Lookup key.
        reg (Optional[Registration]): Input reg.

    Returns:
        bool: Computed result.
    """
    if reg is None:
        return False
    if reg.scope == Scope.SINGLETON:
        return key in scope._singletons  # pylint: disable=protected-access
    if reg.scope == Scope.REQUEST:
        current = ScopeManager.current()
        if current is None:
            return False
        return current._get_raw(key) is not SCOPE_MISSING  # pylint: disable=protected-access
    if reg.scope == Scope.SESSION:
        current = ScopeManager.current_session()
        if current is None:
            return False
        return current._get_raw(key) is not SCOPE_MISSING  # pylint: disable=protected-access
    return False


def _scope_context_for_stats(scope_context: Any) -> Any:
    """Return a ScopeContext for stats extraction.

    Args:
        scope_context (Any): Input scope context.

    Returns:
        Any: Computed result.
    """
    context = getattr(scope_context, 'scope', None)
    return context if context is not None else scope_context
