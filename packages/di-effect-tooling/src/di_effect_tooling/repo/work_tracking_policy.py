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

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'WORK_TRACKING_ALLOWED_PROVIDERS',
    'WORK_TRACKING_DEFAULT_PROVIDER',
    'WORK_TRACKING_POLICY_DEFAULT_PATH',
    'WORK_TRACKING_POLICY_ENV',
    'WORK_TRACKING_POLICY_PATH',
    'WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER',
    'required_env_for_provider',
]

# ============================================================================
# Types and Constants
# ============================================================================

WORK_TRACKING_POLICY_ENV = 'DI_EFFECT_WORK_TRACKING_POLICY_PATH'
WORK_TRACKING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/work_tracking.toml')
WORK_TRACKING_POLICY_PATH = WORK_TRACKING_POLICY_DEFAULT_PATH.as_posix()

WORK_TRACKING_DEFAULT_PROVIDER: object
WORK_TRACKING_ALLOWED_PROVIDERS: object
WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER: object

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
    """
    if not isinstance(raw, dict):
        raise TypeError(f'Expected providers.required_env table, got {type(raw).__name__}')
    mapping: Dict[str, Tuple[str, ...]] = {}
    for provider_name in allowed:
        values = raw.get(provider_name, [])
        if not isinstance(values, list):
            raise TypeError(
                'Expected providers.required_env.{0} list, got {1}'.format(
                    provider_name,
                    type(values).__name__,
                )
            )
        env_names = []
        for index, item in enumerate(values):
            if not isinstance(item, str):
                raise TypeError(
                    'Expected providers.required_env.{0}[{1}] str, got {2}'.format(
                        provider_name,
                        index,
                        type(item).__name__,
                    )
                )
            token = item.strip()
            if token and token not in env_names:
                env_names.append(token)
        mapping[provider_name] = tuple(env_names)
    return mapping


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global WORK_TRACKING_DEFAULT_PROVIDER  # noqa: PLW0603
    global WORK_TRACKING_ALLOWED_PROVIDERS  # noqa: PLW0603
    global WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER  # noqa: PLW0603

    defaults = payload['defaults']
    providers = payload['providers']
    allowed = _as_name_tuple(providers['allowed'], key='providers.allowed')
    default_provider = _as_lower_name(defaults['provider'], key='defaults.provider')
    if default_provider not in allowed:
        raise ValueError(
            'defaults.provider must be in providers.allowed: {0}'.format(default_provider)
        )
    required_env = _as_required_env_mapping(providers['required_env'], allowed=allowed)
    WORK_TRACKING_DEFAULT_PROVIDER = default_provider
    WORK_TRACKING_ALLOWED_PROVIDERS = allowed
    WORK_TRACKING_REQUIRED_ENV_BY_PROVIDER = required_env


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=WORK_TRACKING_POLICY_ENV,
    default_rel=WORK_TRACKING_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
