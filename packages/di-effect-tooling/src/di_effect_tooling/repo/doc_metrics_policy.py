"""Doc metrics policy helpers.

Responsibility: Load doc metrics thresholds and output defaults from policy TOML.
Usage: Import constants in doc metrics checks.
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

DOC_METRICS_SOFT_THRESHOLD = None  # type: object
DOC_METRICS_HARD_THRESHOLD = None  # type: object
DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD = None  # type: object
DOC_METRICS_HEALTH_GOOD_THRESHOLD = None  # type: object
DOC_METRICS_SSOT_SUBDIR = None  # type: object
DOC_METRICS_RESEARCH_SUBDIR = None  # type: object
DOC_METRICS_LARGEST_DOC_LIMIT = None  # type: object
DOC_METRICS_LARGEST_REPORT_LIMIT = None  # type: object
DOC_METRICS_METRICS_PATH = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_positive_int(raw: object) -> int:
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        value = int(raw.strip())
    else:
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < 1:
        raise ValueError(f'Expected positive int, got {value}')
    return value


def _as_rel_path(raw: object) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected str path, got {type(raw).__name__}')
    return normalize_rel_path(raw)


def _apply_payload(payload: dict) -> None:
    global DOC_METRICS_SOFT_THRESHOLD  # noqa: PLW0603
    global DOC_METRICS_HARD_THRESHOLD  # noqa: PLW0603
    global DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD  # noqa: PLW0603
    global DOC_METRICS_HEALTH_GOOD_THRESHOLD  # noqa: PLW0603
    global DOC_METRICS_SSOT_SUBDIR  # noqa: PLW0603
    global DOC_METRICS_RESEARCH_SUBDIR  # noqa: PLW0603
    global DOC_METRICS_LARGEST_DOC_LIMIT  # noqa: PLW0603
    global DOC_METRICS_LARGEST_REPORT_LIMIT  # noqa: PLW0603
    global DOC_METRICS_METRICS_PATH  # noqa: PLW0603

    thresholds = payload['thresholds']
    DOC_METRICS_SOFT_THRESHOLD = _as_positive_int(thresholds['soft'])
    DOC_METRICS_HARD_THRESHOLD = _as_positive_int(thresholds['hard'])
    DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD = _as_positive_int(thresholds['health_excellent'])
    DOC_METRICS_HEALTH_GOOD_THRESHOLD = _as_positive_int(thresholds['health_good'])

    layout = payload['layout']
    raw_ssot = layout['ssot_subdir']
    raw_research = layout['research_subdir']
    if not isinstance(raw_ssot, str) or not isinstance(raw_research, str):
        raise TypeError('layout.ssot_subdir and layout.research_subdir must be strings')
    DOC_METRICS_SSOT_SUBDIR = raw_ssot.strip()
    DOC_METRICS_RESEARCH_SUBDIR = raw_research.strip()

    report = payload['report']
    DOC_METRICS_LARGEST_DOC_LIMIT = _as_positive_int(report['largest_documents_limit'])
    DOC_METRICS_LARGEST_REPORT_LIMIT = _as_positive_int(report['largest_report_limit'])

    output = payload['output']
    DOC_METRICS_METRICS_PATH = _as_rel_path(output['metrics_path'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_METRICS_POLICY_ENV,
    default_rel=DOC_METRICS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
