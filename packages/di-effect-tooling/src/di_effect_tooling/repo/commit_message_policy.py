"""Commit message policy helpers.

Responsibility: Load Conventional Commit defaults from repository policy TOML.
Usage: Import policy constants from commit-message validation scripts.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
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

_DEFAULT_COMMIT_TYPES = ()
_DEFAULT_COMMIT_SUBJECT_MAX = 1
_DEFAULT_MR_TITLE_DRAFT_PREFIXES = ()
_DEFAULT_PROJECT_OVERRIDE_FILE = ''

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
        token = item.strip().lower()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _as_positive_int(raw: object, *, fallback: int) -> int:
    """Convert an integer-like value to a positive int.

    Args:
        raw (object): Candidate integer-like value.
        fallback (int): Fallback integer value.

    Returns:
        int: Positive integer result.
    """
    if isinstance(raw, int):
        return raw if raw > 0 else fallback
    if isinstance(raw, str):
        try:
            parsed = int(raw.strip())
        except ValueError:
            return fallback
        return parsed if parsed > 0 else fallback
    return fallback


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global COMMIT_TYPES  # noqa: PLW0603
    global COMMIT_SUBJECT_MAX  # noqa: PLW0603
    global MR_TITLE_DRAFT_PREFIXES  # noqa: PLW0603
    global PROJECT_OVERRIDE_FILE  # noqa: PLW0603

    conventional = payload.get('conventional_commits')
    if not isinstance(conventional, dict):
        return

    COMMIT_TYPES = _as_string_tuple(
        conventional.get('types'),
        fallback=_DEFAULT_COMMIT_TYPES,
    )
    COMMIT_SUBJECT_MAX = _as_positive_int(
        conventional.get('subject_max'),
        fallback=_DEFAULT_COMMIT_SUBJECT_MAX,
    )
    MR_TITLE_DRAFT_PREFIXES = _as_string_tuple(
        conventional.get('mr_title_draft_prefixes'),
        fallback=_DEFAULT_MR_TITLE_DRAFT_PREFIXES,
    )

    raw_override = conventional.get('project_override_file')
    if isinstance(raw_override, str) and raw_override.strip():
        PROJECT_OVERRIDE_FILE = normalize_rel_path(raw_override)


# ============================================================================
# Module State
# ============================================================================

COMMIT_TYPES = tuple(_DEFAULT_COMMIT_TYPES)
COMMIT_SUBJECT_MAX = _DEFAULT_COMMIT_SUBJECT_MAX
MR_TITLE_DRAFT_PREFIXES = tuple(_DEFAULT_MR_TITLE_DRAFT_PREFIXES)
PROJECT_OVERRIDE_FILE = _DEFAULT_PROJECT_OVERRIDE_FILE

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=COMMIT_MESSAGE_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_COMMIT_TYPES = COMMIT_TYPES
_DEFAULT_COMMIT_SUBJECT_MAX = COMMIT_SUBJECT_MAX
_DEFAULT_MR_TITLE_DRAFT_PREFIXES = MR_TITLE_DRAFT_PREFIXES
_DEFAULT_PROJECT_OVERRIDE_FILE = PROJECT_OVERRIDE_FILE

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=COMMIT_MESSAGE_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
