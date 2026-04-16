"""CI template consistency policy helpers.

Responsibility: Load CI template consistency scan/rule defaults from policy TOML.
Usage: Import constants in CI template consistency checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH',
    'CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH',
    'CI_TEMPLATE_CONSISTENCY_POLICY_DEFAULT_PATH',
    'CI_TEMPLATE_CONSISTENCY_POLICY_ENV',
    'CI_TEMPLATE_CONSISTENCY_POLICY_PATH',
    'CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS',
]

# ============================================================================
# Types and Constants
# ============================================================================

CI_TEMPLATE_CONSISTENCY_POLICY_ENV = 'DI_EFFECT_CI_TEMPLATE_CONSISTENCY_POLICY_PATH'
CI_TEMPLATE_CONSISTENCY_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/ci_template_consistency.toml'
)
CI_TEMPLATE_CONSISTENCY_POLICY_PATH = CI_TEMPLATE_CONSISTENCY_POLICY_DEFAULT_PATH.as_posix()

CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH = None  # type: object
CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH = None  # type: object
CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_required_string(raw: object, *, label: str, normalize_path: bool = False) -> str:
    """Return normalized required string from policy payload.

    Args:
        raw (object): Candidate policy value.
        label (str): Field label used in diagnostics.
        normalize_path (bool): Whether to normalize the value as a relative path.

    Returns:
        str: Normalized non-empty string value.

    Raises:
        TypeError: If ``raw`` is not a string.
        ValueError: If the normalized string is empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw) if normalize_path else raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_string_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    """Return normalized tuple of strings from a TOML list.

    Args:
        raw (object): Candidate list value.
        label (str): Field label used in diagnostics.

    Returns:
        Tuple[str, ...]: Normalized tuple of non-empty string items.

    Raises:
        TypeError: If ``raw`` or any contained item is not a string list.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {label} list[str], got {type(item).__name__}')
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    """Apply policy payload values into module constants.

    Args:
        payload (dict): Parsed policy payload.
    """
    global CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH  # noqa: PLW0603
    global CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH  # noqa: PLW0603
    global CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS  # noqa: PLW0603

    scan = payload['scan']
    CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH = _as_required_string(
        scan['github_template'],
        label='scan.github_template',
        normalize_path=True,
    )
    CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH = _as_required_string(
        scan['gitlab_template'],
        label='scan.gitlab_template',
        normalize_path=True,
    )

    rules = payload['rules']
    CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS = _as_string_tuple(
        rules['shared_required_tokens'],
        label='rules.shared_required_tokens',
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=CI_TEMPLATE_CONSISTENCY_POLICY_ENV,
    default_rel=CI_TEMPLATE_CONSISTENCY_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
