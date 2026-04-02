"""Work-tracking provider selection and readiness helpers.

Responsibility: Resolve provider selection and required environment readiness.
Usage: Use in scripts that must remain tracker-agnostic (GitLab/YouTrack/control-plane).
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
from di_effect_tooling.repo.work_tracking_policy import is_adapter_only_provider
from di_effect_tooling.repo.work_tracking_policy import required_env_for_provider
from di_effect_tooling.repo.work_tracking_policy import single_master_provider
from di_effect_tooling.work_tracking.env_contract import is_generic_placeholder_value
from di_effect_tooling.work_tracking.env_contract import resolve_youtrack_env_config

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_control_plane_lock_status',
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
    provider_config: Optional[Dict[str, object]] = None
    if provider_name == 'youtrack':
        youtrack_config = resolve_youtrack_env_config(env_map)
        missing_env = youtrack_config.missing_required_env
        provider_config = youtrack_config.to_status_payload()
    else:
        missing_env = _missing_env_names(required_env, env_map)
    single_master = single_master_provider()
    adapter_only = is_adapter_only_provider(provider_name)
    payload = {
        'provider': provider_name,
        'default_provider': WORK_TRACKING_DEFAULT_PROVIDER,
        'allowed_providers': list(WORK_TRACKING_ALLOWED_PROVIDERS),
        'required_env': list(required_env),
        'missing_env': list(missing_env),
        'single_master_provider': single_master,
        'adapter_only': adapter_only,
        'adapter_only_providers': [
            name for name in WORK_TRACKING_ALLOWED_PROVIDERS if is_adapter_only_provider(name)
        ],
        'authoritative_provider': provider_name == single_master,
        'ready': not missing_env,
    }
    if provider_config is not None:
        payload['youtrack_env'] = provider_config
    return payload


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


def resolve_control_plane_lock_status(
    provider: Optional[str] = None,
    *,
    allow_adapter_mode: bool = False,
    enforce_single_master: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> Dict[str, object]:
    """Resolve control-plane lock status for selected provider.

    Args:
        provider (Optional[str]): Explicit provider override.
        allow_adapter_mode (bool): Allow adapter-only providers for non-authoritative workflows.
        enforce_single_master (bool): Enforce authoritative single-master provider.
        environ (Optional[Mapping[str, str]]): Environment mapping override.

    Returns:
        Dict[str, object]: Provider payload extended with lock evaluation.
    """
    payload = resolve_work_provider_status(provider, environ=environ)
    provider_name = str(payload['provider'])
    master_name = str(payload['single_master_provider'])
    adapter_only = bool(payload['adapter_only'])
    violations = []

    if adapter_only and not allow_adapter_mode:
        violations.append(
            'provider={0} is adapter-only; enable adapter mode explicitly'.format(provider_name)
        )

    if (
        enforce_single_master
        and provider_name != master_name
        and not (adapter_only and allow_adapter_mode)
    ):
        violations.append(
            'provider must match single-master authority: expected={0} got={1}'.format(
                master_name,
                provider_name,
            )
        )

    payload['enforce_single_master'] = enforce_single_master
    payload['allow_adapter_mode'] = allow_adapter_mode
    payload['violations'] = violations
    payload['allowed_in_current_mode'] = not violations
    payload['control_plane_locked'] = provider_name == master_name and not violations
    return payload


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
        if _is_missing_env_value(raw):
            missing.append(name)
    return tuple(missing)


def _is_missing_env_value(raw: Optional[str]) -> bool:
    """Return whether an env value is effectively missing.

    Args:
        raw (Optional[str]): Candidate raw env value.

    Returns:
        bool: True when the value is empty or a placeholder token.
    """
    return is_generic_placeholder_value(str(raw or ''))
