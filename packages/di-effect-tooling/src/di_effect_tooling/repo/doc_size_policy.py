"""Doc size policy helpers.

Responsibility: Load doc size thresholds and exemptions from policy TOML.
Usage: Import constants in doc size checks.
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
    'DOC_SIZE_DEFAULT_MAX_JOBS',
    'DOC_SIZE_EXEMPT_FILENAMES',
    'DOC_SIZE_HARD_THRESHOLD',
    'DOC_SIZE_PATH_EXEMPTIONS_FILENAME',
    'DOC_SIZE_POLICY_DEFAULT_PATH',
    'DOC_SIZE_POLICY_ENV',
    'DOC_SIZE_POLICY_PATH',
    'DOC_SIZE_SOFT_THRESHOLD',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_SIZE_POLICY_ENV = 'DI_EFFECT_DOC_SIZE_POLICY_PATH'
DOC_SIZE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_size.toml')
DOC_SIZE_POLICY_PATH = DOC_SIZE_POLICY_DEFAULT_PATH.as_posix()

DOC_SIZE_SOFT_THRESHOLD = None  # type: object
DOC_SIZE_HARD_THRESHOLD = None  # type: object
DOC_SIZE_DEFAULT_MAX_JOBS = None  # type: object
DOC_SIZE_PATH_EXEMPTIONS_FILENAME = None  # type: object
DOC_SIZE_EXEMPT_FILENAMES = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_positive_int(raw: object) -> int:
    """Convert integer-like input into positive integer.

    Args:
        raw (object): Candidate integer-like value.

    Returns:
        int: Parsed positive integer.

    Raises:
        TypeError: If the value is not int-like.
        ValueError: If the value cannot be parsed or is less than one.
    """
    if isinstance(raw, int):
        value = raw
    if isinstance(raw, str):
        try:
            value = int(raw.strip())
        except ValueError:
            raise ValueError(f'Expected int-like value, got {raw!r}') from None
    elif not isinstance(raw, int):
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < 1:
        raise ValueError(f'Expected positive int, got {value}')
    return value


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.

    Returns:
        Tuple[str, ...]: Normalized string tuple.

    Raises:
        TypeError: If the payload is not a list of strings.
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

    Raises:
        TypeError: If the payload contains invalid field types.
    """
    global DOC_SIZE_SOFT_THRESHOLD  # noqa: PLW0603
    global DOC_SIZE_HARD_THRESHOLD  # noqa: PLW0603
    global DOC_SIZE_DEFAULT_MAX_JOBS  # noqa: PLW0603
    global DOC_SIZE_PATH_EXEMPTIONS_FILENAME  # noqa: PLW0603
    global DOC_SIZE_EXEMPT_FILENAMES  # noqa: PLW0603

    thresholds = payload['thresholds']
    DOC_SIZE_SOFT_THRESHOLD = _as_positive_int(
        thresholds['soft'],
    )
    DOC_SIZE_HARD_THRESHOLD = _as_positive_int(
        thresholds['hard'],
    )
    DOC_SIZE_DEFAULT_MAX_JOBS = _as_positive_int(
        thresholds['default_max_jobs'],
    )

    exemptions = payload['exemptions']
    raw_file = exemptions['path_exemptions_filename']
    if not isinstance(raw_file, str):
        raise TypeError(
            f'Expected exemptions.path_exemptions_filename str, got {type(raw_file).__name__}'
        )
    DOC_SIZE_PATH_EXEMPTIONS_FILENAME = raw_file.strip()
    DOC_SIZE_EXEMPT_FILENAMES = _as_string_tuple(
        exemptions['file_names'],
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_SIZE_POLICY_ENV,
    default_rel=DOC_SIZE_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
