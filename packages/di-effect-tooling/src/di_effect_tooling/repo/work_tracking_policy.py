"""Work tracking policy helpers.

Responsibility: Load work-tracking provider policy from TOML.
Usage: Import constants in scripts/workflow modules that resolve provider boundaries.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'WORK_TRACKING_ADAPTER_ONLY_PROVIDERS',
    'WORK_TRACKING_ALLOWED_PROVIDERS',
    'WORK_TRACKING_DEFAULT_PROVIDER',
    'WORK_TRACKING_DEFAULT_MCP_PROFILE',
    'WORK_TRACKING_MCP_PROFILE_BY_PROVIDER',
    'WORK_TRACKING_SINGLE_MASTER_PROVIDER',
    'WORK_TRACKING_POLICY_DEFAULT_PATH',
    'WORK_TRACKING_POLICY_ENV',
    'WORK_TRACKING_POLICY_PATH',
    'WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER',
    'is_adapter_only_provider',
    'mcp_profile_for_provider',
    'required_env_for_provider',
    'single_master_provider',
]

# ============================================================================
# Types and Constants
# ============================================================================

WORK_TRACKING_POLICY_ENV = 'DI_EFFECT_WORK_TRACKING_POLICY_PATH'
WORK_TRACKING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/work_tracking.toml')
WORK_TRACKING_POLICY_PATH = WORK_TRACKING_POLICY_DEFAULT_PATH.as_posix()

WORK_TRACKING_DEFAULT_PROVIDER = ''  # type: str
WORK_TRACKING_ALLOWED_PROVIDERS = ()  # type: Tuple[str, ...]
WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER = {}  # type: Dict[str, Tuple[str, ...]]
WORK_TRACKING_SINGLE_MASTER_PROVIDER = ''  # type: str
WORK_TRACKING_ADAPTER_ONLY_PROVIDERS = ()  # type: Tuple[str, ...]
WORK_TRACKING_DEFAULT_MCP_PROFILE = 'agentic-memory'
WORK_TRACKING_MCP_PROFILE_BY_PROVIDER: Dict[str, str] = {
    'control_plane': 'agentic-memory',
    'youtrack': 'agentic-team',
    'gitlab': 'agentic-team-gitlab',
}

# ============================================================================
# Public API
# ============================================================================


def required_env_for_provider(provider: str) -> Tuple[str, ...]:
    """Return required environment variable names for one provider.

    Args:
        provider (str): Provider name.

    Returns:
        Tuple[str, ...]: Required environment variable names.
    """
    key = provider.strip().lower()
    return WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER.get(key, ())


def single_master_provider() -> str:
    """Return canonical single-master control-plane provider name.

    Returns:
        str: Single-master provider name.
    """
    return str(WORK_TRACKING_SINGLE_MASTER_PROVIDER)


def is_adapter_only_provider(provider: str) -> bool:
    """Return whether provider is adapter-only in control-plane policy.

    Args:
        provider (str): Provider name.

    Returns:
        bool: True when provider is configured as adapter-only.
    """
    token = provider.strip().lower()
    return token in WORK_TRACKING_ADAPTER_ONLY_PROVIDERS


def mcp_profile_for_provider(provider: str) -> str:
    """Return preferred MCP profile for one work-tracking provider.

    Args:
        provider (str): Provider name.

    Returns:
        str: Preferred MCP profile name.
    """
    token = provider.strip().lower()
    return WORK_TRACKING_MCP_PROFILE_BY_PROVIDER.get(token, WORK_TRACKING_DEFAULT_MCP_PROFILE)


# ============================================================================
# Private Helpers
# ============================================================================


def _as_lower_name(value: object, *, key: str) -> str:
    """Convert one provider token into a normalized lowercase string.

    Args:
        value (object): Provider token candidate.
        key (str): Diagnostic key path.

    Returns:
        str: Normalized lowercase provider token.

    Raises:
        TypeError: If value is not a string.
        ValueError: If value is empty after normalization.
    """
    if not isinstance(value, str):
        raise TypeError(f'Expected {key} as str, got {type(value).__name__}')
    token = value.strip().lower()
    if not token:
        raise ValueError(f'{key} must be non-empty')
    return token


def _as_name_tuple(raw: object, *, key: str) -> Tuple[str, ...]:
    """Convert a raw provider list into normalized lowercase tuple.

    Args:
        raw (object): Raw provider list candidate.
        key (str): Diagnostic key path.

    Returns:
        Tuple[str, ...]: Normalized provider names.

    Raises:
        TypeError: If raw is not a list of strings.
        ValueError: If the resulting list is empty.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {key} list, got {type(raw).__name__}')
    values = []
    for index, item in enumerate(raw):
        token = _as_lower_name(item, key=f'{key}[{index}]')
        if token not in values:
            values.append(token)
    if not values:
        raise ValueError(f'{key} must include at least one provider')
    return tuple(values)


def _as_optional_name_tuple(raw: object, *, key: str) -> Tuple[str, ...]:
    """Convert an optional provider list into normalized lowercase tuple.

    Args:
        raw (object): Raw provider list candidate.
        key (str): Diagnostic key path.

    Returns:
        Tuple[str, ...]: Normalized provider names (possibly empty).

    Raises:
        TypeError: If ``raw`` is not ``None`` and not a list of strings.
    """
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(f'Expected {key} list, got {type(raw).__name__}')
    values = []
    for index, item in enumerate(raw):
        token = _as_lower_name(item, key=f'{key}[{index}]')
        if token not in values:
            values.append(token)
    return tuple(values)


def _as_required_env_mapping(
    raw: object,
    *,
    allowed: Tuple[str, ...],
) -> Dict[str, Tuple[str, ...]]:
    """Convert provider required-env payload into normalized mapping.

    Args:
        raw (object): Raw mapping payload.
        allowed (Tuple[str, ...]): Allowed provider names.

    Returns:
        Dict[str, Tuple[str, ...]]: Required env mapping by provider.

    Raises:
        TypeError: If payload types are invalid.
    """
    if not isinstance(raw, dict):
        raise TypeError(f'Expected providers.required_env table, got {type(raw).__name__}')
    raw_mapping = cast(Dict[str, object], raw)
    mapping: Dict[str, Tuple[str, ...]] = {}
    for provider_name in allowed:
        values = raw_mapping.get(provider_name)
        if values is None:
            values = []
        if not isinstance(values, list):
            message = (
                f'Expected providers.required_env.{provider_name} list, got {type(values).__name__}'
            )
            raise TypeError(message)
        env_names = []
        for index, item in enumerate(values):
            if not isinstance(item, str):
                message = (
                    f'Expected providers.required_env.{provider_name}[{index}] str, '
                    f'got {type(item).__name__}'
                )
                raise TypeError(message)
            token = item.strip()
            if token and token not in env_names:
                env_names.append(token)
        mapping[provider_name] = tuple(env_names)
    return mapping


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        TypeError: If payload sections have invalid types.
        ValueError: If provider constraints are violated.
    """
    global WORK_TRACKING_DEFAULT_PROVIDER  # noqa: PLW0603
    global WORK_TRACKING_ALLOWED_PROVIDERS  # noqa: PLW0603
    global WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER  # noqa: PLW0603
    global WORK_TRACKING_SINGLE_MASTER_PROVIDER  # noqa: PLW0603
    global WORK_TRACKING_ADAPTER_ONLY_PROVIDERS  # noqa: PLW0603

    defaults = payload['defaults']
    providers = payload['providers']
    allowed = _as_name_tuple(providers['allowed'], key='providers.allowed')
    default_provider = _as_lower_name(defaults['provider'], key='defaults.provider')
    if default_provider not in allowed:
        message = f'defaults.provider must be in providers.allowed: {default_provider}'
        raise ValueError(message)
    control_plane_raw = payload.get('control_plane', {})
    if not isinstance(control_plane_raw, dict):
        message = f'Expected control_plane table, got {type(control_plane_raw).__name__}'
        raise TypeError(message)
    single_master = _as_lower_name(
        control_plane_raw.get('single_master', default_provider),
        key='control_plane.single_master',
    )
    if single_master not in allowed:
        message = f'control_plane.single_master must be in providers.allowed: {single_master}'
        raise ValueError(message)
    adapter_only = _as_optional_name_tuple(
        control_plane_raw.get('adapter_only', []),
        key='control_plane.adapter_only',
    )
    for provider_name in adapter_only:
        if provider_name not in allowed:
            message = (
                f'control_plane.adapter_only provider must be in providers.allowed: {provider_name}'
            )
            raise ValueError(message)
        if provider_name == single_master:
            message = (
                'control_plane.adapter_only must not include single master provider: '
                f'{provider_name}'
            )
            raise ValueError(message)
    required_env = _as_required_env_mapping(providers['required_env'], allowed=allowed)
    WORK_TRACKING_DEFAULT_PROVIDER = default_provider
    WORK_TRACKING_ALLOWED_PROVIDERS = allowed
    WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER = required_env
    WORK_TRACKING_SINGLE_MASTER_PROVIDER = single_master
    WORK_TRACKING_ADAPTER_ONLY_PROVIDERS = adapter_only


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=WORK_TRACKING_POLICY_ENV,
    default_rel=WORK_TRACKING_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
