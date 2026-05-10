"""Work tracking policy helpers.

Responsibility: Load work-tracking provider policy from TOML.
Usage: Import constants in workflow modules that resolve provider boundaries.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import Dict
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_WORK_TRACKING_POLICY_ENV = 'DI_EFFECT_WORK_TRACKING_POLICY_PATH'
_WORK_TRACKING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/work_tracking.toml')
WORK_TRACKING_ARTIFACTS_ROOT = 'var/artifacts/work_tracking'
WORK_TRACKING_CONTROL_PLANE_LOCK_CHECK_JSON = '/'.join(
    (WORK_TRACKING_ARTIFACTS_ROOT, 'control_plane_lock_check.json')
)

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'WORK_TRACKING_DEFAULT_PROVIDER',
    'WORK_TRACKING_ALLOWED_PROVIDERS',
    '_WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER',
    'WORK_TRACKING_SINGLE_MASTER_PROVIDER',
    'WORK_TRACKING_ADAPTER_ONLY_PROVIDERS',
    'WORK_TRACKING_DEFAULT_MCP_PROFILE',
    'WORK_TRACKING_MCP_PROFILE_BY_PROVIDER',
    '_WORK_TRACKING_PROVIDER_BY_MCP_PROFILE',
)

if TYPE_CHECKING:
    WORK_TRACKING_DEFAULT_PROVIDER: str
    WORK_TRACKING_ALLOWED_PROVIDERS: Tuple[str, ...]
    _WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER: Dict[str, Tuple[str, ...]]
    WORK_TRACKING_SINGLE_MASTER_PROVIDER: str
    WORK_TRACKING_ADAPTER_ONLY_PROVIDERS: Tuple[str, ...]
    WORK_TRACKING_DEFAULT_MCP_PROFILE: str
    WORK_TRACKING_MCP_PROFILE_BY_PROVIDER: Dict[str, str]
    _WORK_TRACKING_PROVIDER_BY_MCP_PROFILE: Dict[str, str]

# ============================================================================
# Public API
# ============================================================================


def required_env_for_provider(provider: str) -> Tuple[str, ...]:
    """Return required environment variable names for one provider."""
    key = provider.strip().lower()
    return _work_tracking_policy_tuple_mapping('_WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER').get(
        key, ()
    )


def single_master_provider() -> str:
    """Return canonical single-master control-plane provider name."""
    return _work_tracking_policy_text('WORK_TRACKING_SINGLE_MASTER_PROVIDER')


def is_adapter_only_provider(provider: str) -> bool:
    """Return whether provider is adapter-only in control-plane policy."""
    token = provider.strip().lower()
    return token in _work_tracking_policy_tuple('WORK_TRACKING_ADAPTER_ONLY_PROVIDERS')


def mcp_profile_for_provider(provider: str) -> str:
    """Return preferred MCP profile for one work-tracking provider."""
    token = provider.strip().lower()
    return _work_tracking_policy_text_mapping('WORK_TRACKING_MCP_PROFILE_BY_PROVIDER').get(
        token,
        _work_tracking_policy_text('WORK_TRACKING_DEFAULT_MCP_PROFILE'),
    )


def provider_for_mcp_profile(profile: str) -> str:
    """Return the configured work-tracking provider for one MCP profile."""
    return _work_tracking_policy_text_mapping('_WORK_TRACKING_PROVIDER_BY_MCP_PROFILE').get(
        str(profile or '').strip(),
        '',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _as_lower_name(value: object, *, key: str) -> str:
    """Convert one provider token into a normalized lowercase string."""
    if not isinstance(value, str):
        raise TypeError(f'Expected {key} as str, got {type(value).__name__}')
    token = value.strip().lower()
    if not token:
        raise ValueError(f'{key} must be non-empty')
    return token


def _as_name_tuple(raw: object, *, key: str) -> Tuple[str, ...]:
    """Convert a raw provider list into normalized lowercase tuple."""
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


def _as_non_empty_text(value: object, *, key: str) -> str:
    """Convert one required text field into a normalized non-empty string."""
    if not isinstance(value, str):
        raise TypeError(f'Expected {key} as str, got {type(value).__name__}')
    text = value.strip()
    if not text:
        raise ValueError(f'{key} must be non-empty')
    return text


def _as_optional_name_tuple(raw: object, *, key: str) -> Tuple[str, ...]:
    """Convert an optional provider list into normalized lowercase tuple."""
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
    """Convert provider required-env payload into normalized mapping."""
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


def _as_mcp_profile_mapping(
    raw: object,
    *,
    allowed: Tuple[str, ...],
) -> Dict[str, str]:
    """Convert provider-to-MCP-profile payload into a validated mapping."""
    if not isinstance(raw, dict):
        raise TypeError(f'Expected mcp.profile_by_provider table, got {type(raw).__name__}')
    raw_mapping = cast(Dict[str, object], raw)
    mapping: Dict[str, str] = {}

    for raw_provider in raw_mapping:
        provider_name = _as_lower_name(raw_provider, key='mcp.profile_by_provider.<key>')
        if provider_name not in allowed:
            message = f'mcp.profile_by_provider contains unknown provider: {provider_name}'
            raise ValueError(message)

    for provider_name in allowed:
        if provider_name not in raw_mapping:
            message = f'mcp.profile_by_provider must include provider: {provider_name}'
            raise ValueError(message)
        mapping[provider_name] = _as_non_empty_text(
            raw_mapping[provider_name],
            key=f'mcp.profile_by_provider.{provider_name}',
        )
    return mapping


def _resolve_control_plane_policy(
    raw: object,
    *,
    default_provider: str,
    allowed: Tuple[str, ...],
) -> Tuple[str, Tuple[str, ...]]:
    raw_mapping = mapping_or_empty(raw)
    if not raw_mapping:
        message = f'Expected control_plane table, got {type(raw).__name__}'
        raise TypeError(message)
    single_master = _as_lower_name(
        raw_mapping.get('single_master', default_provider),
        key='control_plane.single_master',
    )
    if single_master not in allowed:
        message = f'control_plane.single_master must be in providers.allowed: {single_master}'
        raise ValueError(message)
    adapter_only = _as_optional_name_tuple(
        raw_mapping.get('adapter_only', []),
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
    return single_master, adapter_only


def _invert_mcp_profile_mapping(mcp_profile_by_provider: Dict[str, str]) -> Dict[str, str]:
    provider_by_mcp_profile: Dict[str, str] = {}
    for provider_name, profile_name in mcp_profile_by_provider.items():
        existing_provider = provider_by_mcp_profile.get(profile_name)
        if existing_provider is not None:
            message = (
                'mcp.profile_by_provider must assign unique profile names: '
                f'profile={profile_name} providers={existing_provider},{provider_name}'
            )
            raise ValueError(message)
        provider_by_mcp_profile[profile_name] = provider_name
    return provider_by_mcp_profile


def _work_tracking_policy_tuple(name: str) -> Tuple[str, ...]:
    return cast(Tuple[str, ...], _BOUND_POLICY_VALUES()[name])


def _work_tracking_policy_text(name: str) -> str:
    return cast(str, _BOUND_POLICY_VALUES()[name])


def _work_tracking_policy_tuple_mapping(name: str) -> Mapping[str, Tuple[str, ...]]:
    return cast(Mapping[str, Tuple[str, ...]], _BOUND_POLICY_VALUES()[name])


def _work_tracking_policy_text_mapping(name: str) -> Mapping[str, str]:
    return cast(Mapping[str, str], _BOUND_POLICY_VALUES()[name])


def _apply_payload(namespace: Dict[str, object], payload: dict) -> None:
    module_globals = namespace
    defaults = payload['defaults']
    providers = payload['providers']
    mcp_raw = payload.get('mcp', {})
    allowed = _as_name_tuple(providers['allowed'], key='providers.allowed')
    default_provider = _as_lower_name(defaults['provider'], key='defaults.provider')
    if default_provider not in allowed:
        message = f'defaults.provider must be in providers.allowed: {default_provider}'
        raise ValueError(message)
    if not isinstance(mcp_raw, dict):
        message = f'Expected mcp table, got {type(mcp_raw).__name__}'
        raise TypeError(message)
    single_master, adapter_only = _resolve_control_plane_policy(
        payload.get('control_plane', {}),
        default_provider=default_provider,
        allowed=allowed,
    )
    required_env = _as_required_env_mapping(providers['required_env'], allowed=allowed)
    default_mcp_profile = _as_non_empty_text(
        mcp_raw.get('default_profile'),
        key='mcp.default_profile',
    )
    mcp_profile_by_provider = _as_mcp_profile_mapping(
        mcp_raw.get('profile_by_provider'),
        allowed=allowed,
    )
    provider_by_mcp_profile = _invert_mcp_profile_mapping(mcp_profile_by_provider)
    mapped_default_profile = mcp_profile_by_provider.get(default_provider, '')
    if mapped_default_profile != default_mcp_profile:
        message = (
            'mcp.default_profile must match provider mapping for defaults.provider: '
            'provider={} mapped={} default_profile={}'
        ).format(default_provider, mapped_default_profile or '<missing>', default_mcp_profile)
        raise ValueError(message)
    module_globals['WORK_TRACKING_DEFAULT_PROVIDER'] = default_provider
    module_globals['WORK_TRACKING_ALLOWED_PROVIDERS'] = allowed
    module_globals['_WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER'] = required_env
    module_globals['WORK_TRACKING_SINGLE_MASTER_PROVIDER'] = single_master
    module_globals['WORK_TRACKING_ADAPTER_ONLY_PROVIDERS'] = adapter_only
    module_globals['WORK_TRACKING_DEFAULT_MCP_PROFILE'] = default_mcp_profile
    module_globals['WORK_TRACKING_MCP_PROFILE_BY_PROVIDER'] = mcp_profile_by_provider
    module_globals['_WORK_TRACKING_PROVIDER_BY_MCP_PROFILE'] = provider_by_mcp_profile


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=_WORK_TRACKING_POLICY_ENV,
    default_rel=_WORK_TRACKING_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
