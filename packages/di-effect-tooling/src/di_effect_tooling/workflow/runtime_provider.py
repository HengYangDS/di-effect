"""Runtime provider resolution and capability helpers.

Responsibility: Map work-tracking provider selection to runtime executor strategy.
Usage: Workflow scripts should use this module instead of hardcoding runtime fallback logic.
Boundary: Selection/capability metadata only; no command execution side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

from di_effect_core.exceptions.config import ConfigError

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_runtime_provider',
    'runtime_provider_capabilities',
]

# ============================================================================
# Types and Constants
# ============================================================================

_RUNTIME_ALLOWED_PROVIDERS = ('control_plane', 'gitlab', 'youtrack', 'noop')
_RUNTIME_FALLBACK_PROVIDER = 'noop'

_RUNTIME_CAPABILITIES = {
    'control_plane': {
        'init_supported': True,
        'execution_supported': True,
        'commit_supported': True,
        'task_bootstrap_supported': True,
        'events_supported': True,
    },
    'gitlab': {
        'init_supported': True,
        'execution_supported': True,
        'commit_supported': True,
        'task_bootstrap_supported': False,
        'events_supported': False,
    },
    'youtrack': {
        'init_supported': True,
        'execution_supported': True,
        'commit_supported': True,
        'task_bootstrap_supported': False,
        'events_supported': False,
    },
    'noop': {
        'init_supported': True,
        'execution_supported': True,
        'commit_supported': True,
        'task_bootstrap_supported': False,
        'events_supported': False,
    },
}

# ============================================================================
# Public API
# ============================================================================


def resolve_runtime_provider(
    work_provider: str,
    *,
    runtime_provider: Optional[str] = None,
) -> Dict[str, object]:
    """Resolve runtime executor provider and strategy.

    Args:
        work_provider (str): Active work-tracking provider.
        runtime_provider (Optional[str]): Optional explicit runtime override.

    Returns:
        Dict[str, object]: Runtime selection payload.

    Raises:
        ConfigError: If the requested work or runtime provider token is empty or unsupported.
    """
    work_token = str(work_provider or '').strip().lower()
    if not work_token:
        raise ConfigError('Empty work provider value', key='work_provider')
    forced = False
    if runtime_provider is not None and str(runtime_provider).strip():
        selected = _normalize_runtime_provider_name(runtime_provider)
        forced = True
    elif work_token in _RUNTIME_ALLOWED_PROVIDERS:
        selected = work_token
    else:
        selected = _RUNTIME_FALLBACK_PROVIDER

    native = selected == work_token
    if forced:
        strategy = 'runtime-override'
    elif native:
        strategy = 'provider-native'
    else:
        strategy = '{0}-fallback'.format(selected)
    return {
        'work_provider': work_token,
        'runtime_provider': selected,
        'native': native,
        'strategy': strategy,
        'forced_override': forced,
        'allowed_runtime_providers': list(_RUNTIME_ALLOWED_PROVIDERS),
        'fallback_runtime_provider': _RUNTIME_FALLBACK_PROVIDER,
    }


def runtime_provider_capabilities(runtime_provider: str) -> Dict[str, object]:
    """Return capability map for a runtime provider.

    Args:
        runtime_provider (str): Runtime provider token to resolve.

    Returns:
        Dict[str, object]: Capability payload for the runtime provider.
    """
    provider = _normalize_runtime_provider_token(runtime_provider)
    raw = dict(_RUNTIME_CAPABILITIES.get(provider) or {})
    return {
        'runtime_provider': provider,
        'init_supported': bool(raw.get('init_supported', False)),
        'execution_supported': bool(raw.get('execution_supported', False)),
        'commit_supported': bool(raw.get('commit_supported', False)),
        'task_bootstrap_supported': bool(raw.get('task_bootstrap_supported', False)),
        'events_supported': bool(raw.get('events_supported', False)),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_runtime_provider_name(value: str) -> str:
    """Normalize and validate a runtime provider token.

    Args:
        value (str): Runtime provider token to normalize.

    Returns:
        str: Normalized runtime provider token.

    Raises:
        ConfigError: If the provider token is empty or unsupported.
    """
    token = str(value or '').strip().lower()
    if not token:
        raise ConfigError('Empty runtime provider value', key='runtime_provider')
    if token not in _RUNTIME_ALLOWED_PROVIDERS:
        raise ConfigError(
            'Unsupported runtime provider',
            key='runtime_provider',
            provider=token,
            allowed=', '.join(_RUNTIME_ALLOWED_PROVIDERS),
        )
    return token


def _normalize_runtime_provider_token(value: str) -> str:
    """Normalize runtime provider token without allow-list validation.

    Args:
        value (str): Runtime provider token to normalize.

    Returns:
        str: Normalized runtime provider token.

    Raises:
        ConfigError: If the provider token is empty.
    """
    token = str(value or '').strip().lower()
    if not token:
        raise ConfigError('Empty runtime provider value', key='runtime_provider')
    return token
