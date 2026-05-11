"""Provider-agnostic task routing for work-tracking adapters.

Responsibility: Route work-item create/update/transition calls through one semantic task port.
Usage: Import from `di_effect_tooling.work_tracking.tasks.routing`.
Boundary: Provider routing only; provider internals live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

import di_effect_tooling.work_tracking.tasks.control_plane as control_plane
import di_effect_tooling.work_tracking.tasks.providers.gitlab.adapter as gitlab_provider
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.work_tracking.runtime.provider import resolve_work_provider_name
from di_effect_tooling.work_tracking.tasks.model import TaskState

# ============================================================================
# Types and Constants
# ============================================================================

_TASK_OPERATION_PROVIDERS = ('control_plane', 'gitlab')
_TASK_STATE_PROVIDERS = ('control_plane', 'gitlab')
_TASK_PROVIDER_FALLBACK = resolve_work_provider_name()
_STATE_PROVIDER_SPECS = {
    'control_plane': (
        control_plane,
        'load_control_plane_state',
        'control_plane-events',
    ),
    'gitlab': (
        gitlab_provider,
        'load_gitlab_state',
        'gitlab-issues',
    ),
}
_OPERATION_PROVIDER_SPECS = {
    'control_plane': {
        'create': (control_plane, 'run_task_add'),
        'update': (control_plane, 'run_task_update'),
        'transition': (control_plane, 'run_task_move'),
    },
    'gitlab': {
        'create': (gitlab_provider, 'run_gitlab_task_add'),
        'update': (gitlab_provider, 'run_gitlab_task_update'),
        'transition': (gitlab_provider, 'run_gitlab_task_move'),
    },
}

# ============================================================================
# Public API
# ============================================================================


def resolve_task_provider(provider: Optional[str] = None) -> str:
    """Resolve task-adapter provider with policy-backed fallback."""
    token = str(provider or _TASK_PROVIDER_FALLBACK).strip().lower()
    return resolve_work_provider_name(token)


def state_supported(provider: Optional[str] = None) -> bool:
    """Return whether provider supports task state loading."""
    provider_name = resolve_task_provider(provider)
    return provider_name in _STATE_PROVIDER_SPECS


def operation_supported(provider: Optional[str] = None) -> bool:
    """Return whether provider supports create/update/transition operations."""
    provider_name = resolve_task_provider(provider)
    return provider_name in _OPERATION_PROVIDER_SPECS


def provider_capabilities(provider: Optional[str] = None) -> Dict[str, object]:
    """Return task-adapter capabilities for one provider."""
    provider_name = resolve_task_provider(provider)
    return {
        'provider': provider_name,
        'state_supported': provider_name in _STATE_PROVIDER_SPECS,
        'operation_supported': provider_name in _OPERATION_PROVIDER_SPECS,
        'supported_state_providers': list(_TASK_STATE_PROVIDERS),
        'supported_operation_providers': list(_TASK_OPERATION_PROVIDERS),
        'fallback_provider': _TASK_PROVIDER_FALLBACK,
    }


def load_work_item_state(provider: Optional[str] = None) -> TaskState:
    """Load existing work-item state for planning and dedupe."""
    provider_name = resolve_task_provider(provider)
    _require_supported_provider(provider_name, capability='state', allowed=_TASK_STATE_PROVIDERS)
    module, callable_name, state_source = _STATE_PROVIDER_SPECS[provider_name]
    loader = _module_callable(module, callable_name)
    tasks, metadata = cast(TaskState, loader())
    normalized = tasks if isinstance(tasks, dict) else {}
    payload: Dict[str, object] = {
        'provider': provider_name,
        'state_source': state_source,
        'capabilities': provider_capabilities(provider_name),
    }
    if isinstance(metadata, dict):
        payload.update(metadata)
    return normalized, payload


def create_work_item(
    payload: object,
    *,
    provider: Optional[str] = None,
) -> int:
    """Create one work item through the resolved provider adapter."""
    return _run_work_item_operation(
        payload,
        provider=provider,
        capability='create',
        operation='create',
    )


def update_work_item(
    payload: object,
    *,
    provider: Optional[str] = None,
) -> int:
    """Update one work item through the resolved provider adapter."""
    return _run_work_item_operation(
        payload,
        provider=provider,
        capability='update',
        operation='update',
    )


def transition_work_item(
    payload: object,
    *,
    provider: Optional[str] = None,
) -> int:
    """Transition one work item through the resolved provider adapter."""
    return _run_work_item_operation(
        payload,
        provider=provider,
        capability='transition',
        operation='transition',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run_work_item_operation(
    payload: object,
    *,
    provider: Optional[str],
    capability: str,
    operation: str,
) -> int:
    provider_name = resolve_task_provider(provider)
    _require_supported_provider(
        provider_name,
        capability=capability,
        allowed=_TASK_OPERATION_PROVIDERS,
    )
    module, callable_name = _OPERATION_PROVIDER_SPECS[provider_name][operation]
    handler = _module_callable(module, callable_name)
    return cast(int, handler(payload))


def _module_callable(module: object, callable_name: str) -> Callable[..., object]:
    candidate = getattr(module, callable_name, None)
    if not callable(candidate):
        message = 'Resolved task adapter attribute is not callable: module={} name={}'.format(
            getattr(module, '__name__', repr(module)),
            callable_name,
        )
        raise TypeError(message)
    return cast(Callable[..., object], candidate)


def _require_supported_provider(
    provider_name: str,
    *,
    capability: str,
    allowed: Tuple[str, ...],
) -> None:
    if provider_name in allowed:
        return
    raise _unsupported_provider_error(provider_name, capability=capability, allowed=allowed)


def _unsupported_provider_error(
    provider_name: str,
    *,
    capability: str,
    allowed: Tuple[str, ...],
) -> ConfigError:
    return ConfigError(
        'Unsupported work provider for task adapter capability',
        key='provider',
        provider=provider_name,
        capability=capability,
        allowed=', '.join(allowed),
    )
