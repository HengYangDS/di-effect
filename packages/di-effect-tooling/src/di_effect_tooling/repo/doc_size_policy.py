"""Doc size policy helpers.

Responsibility: Load doc size thresholds and exemptions from policy TOML.
Usage: Import constants in doc size checks.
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

_DEFAULT_SOFT_THRESHOLD = 500
_DEFAULT_HARD_THRESHOLD = 750
_DEFAULT_MAX_JOBS = 8
_DEFAULT_PATH_EXEMPTIONS_FILENAME = '.size_exemptions.txt'
_DEFAULT_EXEMPT_FILENAMES = (
    '03_GLOSSARY.md',
    '02_DEVELOPER_CHEATSHEET.md',
    '01_QUICK_REFERENCE.md',
    'ADR_AUDIT_REPORT.md',
    '00_AUDIT_REPORT.md',
    '01_QUICK_START.md',
    '02_LIFECYCLE_DIAGNOSTICS.md',
    '16_QUANT_PLATFORM_BLUEPRINT.md',
    '02_OVERVIEW.md',
    '90_APPENDIX.md',
    '04_RELIABILITY_INTEGRATION.md',
    '02_MIGRATION_GUIDE.md',
    '02_DI_SYSTEM.md',
    '01_LAYERS_DSL.md',
    '08_APPLICATION_PATTERNS.md',
    '01_CORE_TYPES_SPEC.md',
    '03_SQL_DOLPHINDB.md',
    '06_GOVERNANCE_OBSERVABILITY.md',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _as_positive_int(raw: object, *, fallback: int) -> int:
    """Convert integer-like input into positive integer.

    Args:
        raw (object): Candidate integer-like value.
        fallback (int): Fallback integer value.

    Returns:
        int: Parsed positive integer, or fallback.
    """
    if isinstance(raw, int):
        return raw if raw >= 1 else fallback
    if isinstance(raw, str):
        try:
            parsed = int(raw.strip())
        except ValueError:
            return fallback
        return parsed if parsed >= 1 else fallback
    return fallback


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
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
    global DOC_SIZE_SOFT_THRESHOLD  # noqa: PLW0603
    global DOC_SIZE_HARD_THRESHOLD  # noqa: PLW0603
    global DOC_SIZE_DEFAULT_MAX_JOBS  # noqa: PLW0603
    global DOC_SIZE_PATH_EXEMPTIONS_FILENAME  # noqa: PLW0603
    global DOC_SIZE_EXEMPT_FILENAMES  # noqa: PLW0603

    thresholds = payload.get('thresholds')
    if isinstance(thresholds, dict):
        DOC_SIZE_SOFT_THRESHOLD = _as_positive_int(
            thresholds.get('soft'),
            fallback=_DEFAULT_SOFT_THRESHOLD,
        )
        DOC_SIZE_HARD_THRESHOLD = _as_positive_int(
            thresholds.get('hard'),
            fallback=_DEFAULT_HARD_THRESHOLD,
        )
        DOC_SIZE_DEFAULT_MAX_JOBS = _as_positive_int(
            thresholds.get('default_max_jobs'),
            fallback=_DEFAULT_MAX_JOBS,
        )

    exemptions = payload.get('exemptions')
    if isinstance(exemptions, dict):
        raw_file = exemptions.get('path_exemptions_filename')
        if isinstance(raw_file, str) and raw_file.strip():
            DOC_SIZE_PATH_EXEMPTIONS_FILENAME = raw_file.strip()
        DOC_SIZE_EXEMPT_FILENAMES = _as_string_tuple(
            exemptions.get('file_names'),
            fallback=_DEFAULT_EXEMPT_FILENAMES,
        )


# ============================================================================
# Module State
# ============================================================================

DOC_SIZE_SOFT_THRESHOLD = _DEFAULT_SOFT_THRESHOLD
DOC_SIZE_HARD_THRESHOLD = _DEFAULT_HARD_THRESHOLD
DOC_SIZE_DEFAULT_MAX_JOBS = _DEFAULT_MAX_JOBS
DOC_SIZE_PATH_EXEMPTIONS_FILENAME = _DEFAULT_PATH_EXEMPTIONS_FILENAME
DOC_SIZE_EXEMPT_FILENAMES = tuple(_DEFAULT_EXEMPT_FILENAMES)

_POLICY_PAYLOAD = load_toml_policy(
    env_key=DOC_SIZE_POLICY_ENV,
    default_rel=DOC_SIZE_POLICY_DEFAULT_PATH,
)
if _POLICY_PAYLOAD is not None:
    _apply_payload(_POLICY_PAYLOAD)
