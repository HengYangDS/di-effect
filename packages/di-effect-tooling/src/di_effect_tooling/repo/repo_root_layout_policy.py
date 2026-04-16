"""Repo root layout policy helpers.

Responsibility: Load repo-root allowlist policy from TOML.
Usage: Import policy constants in repo-root layout checks.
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
    'REPO_ROOT_ALLOWED_DIRS',
    'REPO_ROOT_ALLOWED_FILES',
    'REPO_ROOT_LAYOUT_POLICY_DEFAULT_PATH',
    'REPO_ROOT_LAYOUT_POLICY_ENV',
    'REPO_ROOT_LAYOUT_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

REPO_ROOT_LAYOUT_POLICY_ENV = 'DI_EFFECT_REPO_ROOT_LAYOUT_POLICY_PATH'
REPO_ROOT_LAYOUT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/repo_root_layout.toml')
REPO_ROOT_LAYOUT_POLICY_PATH = REPO_ROOT_LAYOUT_POLICY_DEFAULT_PATH.as_posix()

REPO_ROOT_ALLOWED_DIRS = None  # type: object
REPO_ROOT_ALLOWED_FILES = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_root_entry_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of root-entry names.

    Args:
        raw (object): Candidate list payload.

    Returns:
        Tuple[str, ...]: Normalized root-entry names.

    Raises:
        TypeError: If ``raw`` is not ``list[str]``.
        ValueError: If one entry is empty or contains path separators.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item)
        if not token:
            continue
        if '/' in token or '\\' in token:
            raise ValueError(f'Root entry names must not contain path separators: {token!r}')
        if token in seen:
            continue
        seen.add(token)
        values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global REPO_ROOT_ALLOWED_DIRS  # noqa: PLW0603
    global REPO_ROOT_ALLOWED_FILES  # noqa: PLW0603

    repo_root = payload['repo_root']
    REPO_ROOT_ALLOWED_DIRS = _as_root_entry_tuple(repo_root['allowed_dirs'])
    REPO_ROOT_ALLOWED_FILES = _as_root_entry_tuple(repo_root['allowed_files'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=REPO_ROOT_LAYOUT_POLICY_ENV,
    default_rel=REPO_ROOT_LAYOUT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
