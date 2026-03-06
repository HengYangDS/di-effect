"""Doc metrics policy helpers.

Responsibility: Load doc metrics thresholds and output defaults from policy TOML.
Usage: Import constants in doc metrics checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_METRICS_HARD_THRESHOLD',
    'DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD',
    'DOC_METRICS_HEALTH_GOOD_THRESHOLD',
    'DOC_METRICS_LARGEST_DOC_LIMIT',
    'DOC_METRICS_LARGEST_REPORT_LIMIT',
    'DOC_METRICS_METRICS_PATH',
    'DOC_METRICS_POLICY_DEFAULT_PATH',
    'DOC_METRICS_POLICY_ENV',
    'DOC_METRICS_POLICY_PATH',
    'DOC_METRICS_RESEARCH_SUBDIR',
    'DOC_METRICS_SOFT_THRESHOLD',
    'DOC_METRICS_SSOT_SUBDIR',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_METRICS_POLICY_ENV = 'DI_EFFECT_DOC_METRICS_POLICY_PATH'
DOC_METRICS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_metrics.toml')
DOC_METRICS_POLICY_PATH = DOC_METRICS_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_SOFT_THRESHOLD = 1
_DEFAULT_HARD_THRESHOLD = 1
_DEFAULT_HEALTH_EXCELLENT_THRESHOLD = 1
_DEFAULT_HEALTH_GOOD_THRESHOLD = 1
_DEFAULT_SSOT_SUBDIR = ''
_DEFAULT_RESEARCH_SUBDIR = ''
_DEFAULT_LARGEST_DOC_LIMIT = 1
_DEFAULT_LARGEST_REPORT_LIMIT = 1
_DEFAULT_METRICS_PATH = ''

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


def _as_rel_path(raw: object, *, fallback: str) -> str:
    """Convert path token to normalized relative path.

    Args:
        raw (object): Candidate path token.
        fallback (str): Fallback path token.

    Returns:
        str: Normalized relative path.
    """
    if not isinstance(raw, str):
        return fallback
    token = normalize_rel_path(raw)
    return token if token else fallback


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global DOC_METRICS_SOFT_THRESHOLD  # noqa: PLW0603
    global DOC_METRICS_HARD_THRESHOLD  # noqa: PLW0603
    global DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD  # noqa: PLW0603
    global DOC_METRICS_HEALTH_GOOD_THRESHOLD  # noqa: PLW0603
    global DOC_METRICS_SSOT_SUBDIR  # noqa: PLW0603
    global DOC_METRICS_RESEARCH_SUBDIR  # noqa: PLW0603
    global DOC_METRICS_LARGEST_DOC_LIMIT  # noqa: PLW0603
    global DOC_METRICS_LARGEST_REPORT_LIMIT  # noqa: PLW0603
    global DOC_METRICS_METRICS_PATH  # noqa: PLW0603

    thresholds = payload.get('thresholds')
    if isinstance(thresholds, dict):
        DOC_METRICS_SOFT_THRESHOLD = _as_positive_int(
            thresholds.get('soft'),
            fallback=_DEFAULT_SOFT_THRESHOLD,
        )
        DOC_METRICS_HARD_THRESHOLD = _as_positive_int(
            thresholds.get('hard'),
            fallback=_DEFAULT_HARD_THRESHOLD,
        )
        DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD = _as_positive_int(
            thresholds.get('health_excellent'),
            fallback=_DEFAULT_HEALTH_EXCELLENT_THRESHOLD,
        )
        DOC_METRICS_HEALTH_GOOD_THRESHOLD = _as_positive_int(
            thresholds.get('health_good'),
            fallback=_DEFAULT_HEALTH_GOOD_THRESHOLD,
        )

    layout = payload.get('layout')
    if isinstance(layout, dict):
        raw_ssot = layout.get('ssot_subdir')
        if isinstance(raw_ssot, str) and raw_ssot.strip():
            DOC_METRICS_SSOT_SUBDIR = raw_ssot.strip()
        raw_research = layout.get('research_subdir')
        if isinstance(raw_research, str) and raw_research.strip():
            DOC_METRICS_RESEARCH_SUBDIR = raw_research.strip()

    report = payload.get('report')
    if isinstance(report, dict):
        DOC_METRICS_LARGEST_DOC_LIMIT = _as_positive_int(
            report.get('largest_documents_limit'),
            fallback=_DEFAULT_LARGEST_DOC_LIMIT,
        )
        DOC_METRICS_LARGEST_REPORT_LIMIT = _as_positive_int(
            report.get('largest_report_limit'),
            fallback=_DEFAULT_LARGEST_REPORT_LIMIT,
        )

    output = payload.get('output')
    if isinstance(output, dict):
        DOC_METRICS_METRICS_PATH = _as_rel_path(
            output.get('metrics_path'),
            fallback=_DEFAULT_METRICS_PATH,
        )


# ============================================================================
# Module State
# ============================================================================

DOC_METRICS_SOFT_THRESHOLD = _DEFAULT_SOFT_THRESHOLD
DOC_METRICS_HARD_THRESHOLD = _DEFAULT_HARD_THRESHOLD
DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD = _DEFAULT_HEALTH_EXCELLENT_THRESHOLD
DOC_METRICS_HEALTH_GOOD_THRESHOLD = _DEFAULT_HEALTH_GOOD_THRESHOLD
DOC_METRICS_SSOT_SUBDIR = _DEFAULT_SSOT_SUBDIR
DOC_METRICS_RESEARCH_SUBDIR = _DEFAULT_RESEARCH_SUBDIR
DOC_METRICS_LARGEST_DOC_LIMIT = _DEFAULT_LARGEST_DOC_LIMIT
DOC_METRICS_LARGEST_REPORT_LIMIT = _DEFAULT_LARGEST_REPORT_LIMIT
DOC_METRICS_METRICS_PATH = _DEFAULT_METRICS_PATH

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DOC_METRICS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_SOFT_THRESHOLD = DOC_METRICS_SOFT_THRESHOLD
_DEFAULT_HARD_THRESHOLD = DOC_METRICS_HARD_THRESHOLD
_DEFAULT_HEALTH_EXCELLENT_THRESHOLD = DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD
_DEFAULT_HEALTH_GOOD_THRESHOLD = DOC_METRICS_HEALTH_GOOD_THRESHOLD
_DEFAULT_SSOT_SUBDIR = DOC_METRICS_SSOT_SUBDIR
_DEFAULT_RESEARCH_SUBDIR = DOC_METRICS_RESEARCH_SUBDIR
_DEFAULT_LARGEST_DOC_LIMIT = DOC_METRICS_LARGEST_DOC_LIMIT
_DEFAULT_LARGEST_REPORT_LIMIT = DOC_METRICS_LARGEST_REPORT_LIMIT
_DEFAULT_METRICS_PATH = DOC_METRICS_METRICS_PATH

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DOC_METRICS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
