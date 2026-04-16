"""Root artifacts policy helpers.

Responsibility: Load root-artifact detection patterns from policy TOML.
Usage: Import constants in root artifact checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ROOT_ARTIFACTS',
    'ROOT_ARTIFACTS_POLICY_DEFAULT_PATH',
    'ROOT_ARTIFACTS_POLICY_ENV',
    'ROOT_ARTIFACTS_POLICY_PATH',
    'ROOT_GLOBS',
    'ROOT_MEMORY_PLACEHOLDER_GLOBS',
    'ROOT_PRESERVE_FIRST_ARTIFACTS',
    'ROOT_SQLITE_GLOBS',
]

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_ARTIFACTS_POLICY_ENV = 'DI_EFFECT_ROOT_ARTIFACTS_POLICY_PATH'
ROOT_ARTIFACTS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/root_artifacts.toml')
ROOT_ARTIFACTS_POLICY_PATH = ROOT_ARTIFACTS_POLICY_DEFAULT_PATH.as_posix()

ROOT_ARTIFACTS = None  # type: object
ROOT_GLOBS = None  # type: object
ROOT_SQLITE_GLOBS = None  # type: object
ROOT_MEMORY_PLACEHOLDER_GLOBS = None  # type: object
ROOT_PRESERVE_FIRST_ARTIFACTS = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list value.

    Returns:
        Tuple[str, ...]: Normalized string tuple.

    Raises:
        TypeError: Raised when the payload is not a list of strings.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global ROOT_ARTIFACTS  # noqa: PLW0603
    global ROOT_GLOBS  # noqa: PLW0603
    global ROOT_SQLITE_GLOBS  # noqa: PLW0603
    global ROOT_MEMORY_PLACEHOLDER_GLOBS  # noqa: PLW0603
    global ROOT_PRESERVE_FIRST_ARTIFACTS  # noqa: PLW0603

    root_table = payload['root']
    ROOT_ARTIFACTS = _as_string_tuple(
        root_table['artifacts'],
    )
    ROOT_GLOBS = _as_string_tuple(
        root_table['globs'],
    )
    ROOT_SQLITE_GLOBS = _as_string_tuple(
        root_table['sqlite_globs'],
    )
    ROOT_MEMORY_PLACEHOLDER_GLOBS = _as_string_tuple(
        root_table['memory_placeholder_globs'],
    )
    ROOT_PRESERVE_FIRST_ARTIFACTS = _as_string_tuple(
        root_table.get('preserve_first_artifacts', []),
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=ROOT_ARTIFACTS_POLICY_ENV,
    default_rel=ROOT_ARTIFACTS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
