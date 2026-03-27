"""Ty baseline policy helpers.

Responsibility: Load ty baseline governance defaults from policy TOML.
Usage: Import constants in ty baseline checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TY_BASELINE_ALLOW_INCREASE_ENV',
    'TY_BASELINE_DEFAULT_PATH',
    'TY_BASELINE_POLICY_DEFAULT_PATH',
    'TY_BASELINE_POLICY_ENV',
    'TY_BASELINE_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

TY_BASELINE_POLICY_ENV = 'DI_EFFECT_TY_BASELINE_POLICY_PATH'
TY_BASELINE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/ty_baseline.toml')
TY_BASELINE_POLICY_PATH = TY_BASELINE_POLICY_DEFAULT_PATH.as_posix()

TY_BASELINE_DEFAULT_PATH: object
TY_BASELINE_ALLOW_INCREASE_ENV: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_required_string(raw: object, *, label: str, normalize_path: bool = False) -> str:
    """Return normalized required string from policy payload.

    Args:
        raw (object): Raw string-like payload.
        label (str): Field label used in validation errors.
        normalize_path (bool): When True, normalize the string as a relative path.

    Returns:
        str: Normalized non-empty string value.

    Raises:
        TypeError: If the payload is not a string.
        ValueError: If the normalized string is empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw) if normalize_path else raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _apply_payload(payload: dict) -> None:
    """Apply policy payload values into module constants.

    Args:
        payload (dict): Parsed policy payload.
    """
    global TY_BASELINE_DEFAULT_PATH  # noqa: PLW0603
    global TY_BASELINE_ALLOW_INCREASE_ENV  # noqa: PLW0603

    paths = payload['paths']
    TY_BASELINE_DEFAULT_PATH = _as_required_string(
        paths['baseline'],
        label='paths.baseline',
        normalize_path=True,
    )

    env = payload['env']
    TY_BASELINE_ALLOW_INCREASE_ENV = _as_required_string(
        env['allow_increase'],
        label='env.allow_increase',
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=TY_BASELINE_POLICY_ENV,
    default_rel=TY_BASELINE_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
