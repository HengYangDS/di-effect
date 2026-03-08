"""Work-tracking provider selection and readiness helpers.

Responsibility: Resolve provider selection and required environment readiness.
Usage: Use in scripts that must remain tracker-agnostic (GitLab/YouTrack/DECP-2).
Boundary: Pure config/env evaluation; no network calls and no side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking_policy import required_env_for_provider

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_work_provider_name',
    'resolve_work_provider_status',
    'resolve_work_provider_summary',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_work_provider_name(provider: Optional[str] = None) -> str:
    """Resolve provider name from override or policy default.

    Args:
        provider (Optional[str]): Explicit provider override.

    Returns:
        str: Canonical provider name.

    Raises:
        ConfigError: If provider is unknown.
    """
    token = (provider or WORK_TRACKING_DEFAULT_PROVIDER).strip().lower()
    if not token:
        raise ConfigError('Empty work provider value', key='provider')
    if token not in WORK_TRACKING_ALLOWED_PROVIDERS:
        raise ConfigError(
            'Unsupported work provider',
            key='provider',
            provider=token,
            allowed=', '.join(WORK_TRACKING_ALLOWED_PROVIDERS),
        )
    return token


def resolve_work_provider_status(
    provider: Optional[str] = None,
    *,
    environ: Optional[Mapping[str, str]] = None,
) -> Dict[str, object]:
    """Resolve provider readiness status for runtime use.

    Args:
        provider (Optional[str]): Explicit provider override.
        environ (Optional[Mapping[str, str]]): Environment mapping override.

    Returns:
        Dict[str, object]: Structured provider status payload.
    """
    provider_name = resolve_work_provider_name(provider)
    env_map = dict(environ or os.environ)
    required_env = required_env_for_provider(provider_name)
    missing_env = _missing_env_names(required_env, env_map)
    return {
        'provider': provider_name,
        'default_provider': WORK_TRACKING_DEFAULT_PROVIDER,
        'allowed_providers': list(WORK_TRACKING_ALLOWED_PROVIDERS),
        'required_env': list(required_env),
        'missing_env': list(missing_env),
        'ready': not missing_env,
    }


def resolve_work_provider_summary(
    provider: Optional[str] = None,
    *,
    environ: Optional[Mapping[str, str]] = None,
) -> str:
    """Render one-line provider summary for logs.

    Args:
        provider (Optional[str]): Explicit provider override.
        environ (Optional[Mapping[str, str]]): Environment mapping override.

    Returns:
        str: One-line summary string.
    """
    payload = resolve_work_provider_status(provider, environ=environ)
    missing = payload['missing_env']
    if isinstance(missing, list) and missing:
        return 'provider={0} ready=no missing_env={1}'.format(
            payload['provider'],
            ','.join(str(item) for item in missing),
        )
    return 'provider={0} ready=yes'.format(payload['provider'])


# ============================================================================
# Private Helpers
# ============================================================================


def _missing_env_names(
    required_env: Sequence[str],
    environ: Mapping[str, str],
) -> Tuple[str, ...]:
    """Return missing environment variable names in stable order.

    Args:
        required_env (Sequence[str]): Required env variable names.
        environ (Mapping[str, str]): Environment mapping.

    Returns:
        Tuple[str, ...]: Missing env names.
    """
    missing = []
    for name in required_env:
        raw = environ.get(name)
        if raw is None or not raw.strip():
            missing.append(name)
    return tuple(missing)
