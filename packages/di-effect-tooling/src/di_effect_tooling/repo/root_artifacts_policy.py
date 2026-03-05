"""Root artifacts policy helpers.

Responsibility: Load root-artifact detection patterns from policy TOML.
Usage: Import constants in root artifact checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy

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
    'ROOT_SQLITE_GLOBS',
]

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_ARTIFACTS_POLICY_ENV = 'DI_EFFECT_ROOT_ARTIFACTS_POLICY_PATH'
ROOT_ARTIFACTS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/root_artifacts.toml')
ROOT_ARTIFACTS_POLICY_PATH = ROOT_ARTIFACTS_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_ROOT_ARTIFACTS = (
    '.benchmarks',
    '.pytest_cache',
    '.hypothesis',
    '.mypy_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'venv',
    '__pycache__',
    '.coverage',
    'coverage.xml',
    'coverage.json',
    'htmlcov',
    'junit.xml',
    'benchmarks',
    'test-reports',
    'allure-results',
    'allure-report',
)
_DEFAULT_ROOT_GLOBS = ('.coverage.*',)
_DEFAULT_ROOT_SQLITE_GLOBS = ('*.db', '*.db-shm', '*.db-wal', '*.db-journal')
_DEFAULT_ROOT_MEMORY_PLACEHOLDER_GLOBS = ('*MEMORY_DB_PATH*',)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list value.
        fallback (Sequence[str]): Fallback tuple source.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global ROOT_ARTIFACTS  # noqa: PLW0603
    global ROOT_GLOBS  # noqa: PLW0603
    global ROOT_SQLITE_GLOBS  # noqa: PLW0603
    global ROOT_MEMORY_PLACEHOLDER_GLOBS  # noqa: PLW0603

    root_table = payload.get('root')
    if not isinstance(root_table, dict):
        return
    ROOT_ARTIFACTS = _as_string_tuple(
        root_table.get('artifacts'),
        fallback=_DEFAULT_ROOT_ARTIFACTS,
    )
    ROOT_GLOBS = _as_string_tuple(
        root_table.get('globs'),
        fallback=_DEFAULT_ROOT_GLOBS,
    )
    ROOT_SQLITE_GLOBS = _as_string_tuple(
        root_table.get('sqlite_globs'),
        fallback=_DEFAULT_ROOT_SQLITE_GLOBS,
    )
    ROOT_MEMORY_PLACEHOLDER_GLOBS = _as_string_tuple(
        root_table.get('memory_placeholder_globs'),
        fallback=_DEFAULT_ROOT_MEMORY_PLACEHOLDER_GLOBS,
    )


# ============================================================================
# Module State
# ============================================================================

ROOT_ARTIFACTS = tuple(_DEFAULT_ROOT_ARTIFACTS)
ROOT_GLOBS = tuple(_DEFAULT_ROOT_GLOBS)
ROOT_SQLITE_GLOBS = tuple(_DEFAULT_ROOT_SQLITE_GLOBS)
ROOT_MEMORY_PLACEHOLDER_GLOBS = tuple(_DEFAULT_ROOT_MEMORY_PLACEHOLDER_GLOBS)

_POLICY_PAYLOAD = load_toml_policy(
    env_key=ROOT_ARTIFACTS_POLICY_ENV,
    default_rel=ROOT_ARTIFACTS_POLICY_DEFAULT_PATH,
)
if _POLICY_PAYLOAD is not None:
    _apply_payload(_POLICY_PAYLOAD)
