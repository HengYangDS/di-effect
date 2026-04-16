"""Commit message policy helpers.

Responsibility: Load Conventional Commit defaults from repository policy TOML.
Usage: Import policy constants from commit-message validation scripts.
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
    'COMMIT_MESSAGE_POLICY_DEFAULT_PATH',
    'COMMIT_MESSAGE_POLICY_ENV',
    'COMMIT_MESSAGE_POLICY_PATH',
    'COMMIT_SUBJECT_MAX',
    'COMMIT_TYPES',
    'MR_TITLE_DRAFT_PREFIXES',
    'PROJECT_OVERRIDE_FILE',
]

# ============================================================================
# Types and Constants
# ============================================================================

COMMIT_MESSAGE_POLICY_ENV = 'DI_EFFECT_COMMIT_MESSAGE_POLICY_PATH'
COMMIT_MESSAGE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/commit_message.toml')
COMMIT_MESSAGE_POLICY_PATH = COMMIT_MESSAGE_POLICY_DEFAULT_PATH.as_posix()

COMMIT_TYPES = None  # type: object
COMMIT_SUBJECT_MAX = None  # type: object
MR_TITLE_DRAFT_PREFIXES = None  # type: object
PROJECT_OVERRIDE_FILE = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip().lower()
        if token:
            values.append(token)
    return tuple(values)


def _as_positive_int(raw: object) -> int:
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        value = int(raw.strip())
    else:
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value <= 0:
        raise ValueError(f'Expected positive int, got {value}')
    return value


def _apply_payload(payload: dict) -> None:
    global COMMIT_TYPES  # noqa: PLW0603
    global COMMIT_SUBJECT_MAX  # noqa: PLW0603
    global MR_TITLE_DRAFT_PREFIXES  # noqa: PLW0603
    global PROJECT_OVERRIDE_FILE  # noqa: PLW0603

    conventional = payload['conventional_commits']

    COMMIT_TYPES = _as_string_tuple(conventional['types'])
    COMMIT_SUBJECT_MAX = _as_positive_int(conventional['subject_max'])
    MR_TITLE_DRAFT_PREFIXES = _as_string_tuple(conventional['mr_title_draft_prefixes'])

    raw_override = conventional['project_override_file']
    if not isinstance(raw_override, str):
        raise TypeError(f'Expected project_override_file str, got {type(raw_override).__name__}')
    PROJECT_OVERRIDE_FILE = normalize_rel_path(raw_override)


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=COMMIT_MESSAGE_POLICY_ENV,
    default_rel=COMMIT_MESSAGE_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
