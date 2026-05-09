"""Doc metrics policy helpers.

Responsibility: Load doc metrics thresholds and output defaults from policy TOML.
Usage: Import constants in doc metrics checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

DOC_METRICS_POLICY_ENV = 'DI_EFFECT_DOC_METRICS_POLICY_PATH'
DOC_METRICS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_metrics.toml')
DOC_METRICS_POLICY_PATH = DOC_METRICS_POLICY_DEFAULT_PATH.as_posix()
DOC_METRICS_SOFT_THRESHOLD: object
DOC_METRICS_HARD_THRESHOLD: object
DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD: object
DOC_METRICS_HEALTH_GOOD_THRESHOLD: object
DOC_METRICS_SSOT_SUBDIR: object
DOC_METRICS_RESEARCH_SUBDIR: object
DOC_METRICS_LARGEST_DOC_LIMIT: object
DOC_METRICS_LARGEST_REPORT_LIMIT: object
DOC_METRICS_METRICS_PATH: object
_THRESHOLD_BINDINGS = (
    ('DOC_METRICS_SOFT_THRESHOLD', 'soft', 1),
    ('DOC_METRICS_HARD_THRESHOLD', 'hard', 1),
    ('DOC_METRICS_HEALTH_EXCELLENT_THRESHOLD', 'health_excellent', 1),
    ('DOC_METRICS_HEALTH_GOOD_THRESHOLD', 'health_good', 1),
)
_LAYOUT_BINDINGS = (
    ('DOC_METRICS_SSOT_SUBDIR', 'ssot_subdir'),
    ('DOC_METRICS_RESEARCH_SUBDIR', 'research_subdir'),
)
_REPORT_BINDINGS = (
    ('DOC_METRICS_LARGEST_DOC_LIMIT', 'largest_documents_limit', 1),
    ('DOC_METRICS_LARGEST_REPORT_LIMIT', 'largest_report_limit', 1),
)
_OUTPUT_BINDINGS = (('DOC_METRICS_METRICS_PATH', 'metrics_path'),)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> None:
    module_globals = globals()
    thresholds = payload['thresholds']
    bind_int_fields(
        module_globals,
        thresholds,
        section='thresholds',
        bindings=_THRESHOLD_BINDINGS,
    )

    layout = payload['layout']
    bind_string_fields(
        module_globals,
        layout,
        section='layout',
        bindings=_LAYOUT_BINDINGS,
    )

    report = payload['report']
    bind_int_fields(
        module_globals,
        report,
        section='report',
        bindings=_REPORT_BINDINGS,
    )

    bind_path_fields(
        module_globals,
        payload['output'],
        section='output',
        bindings=_OUTPUT_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_METRICS_POLICY_ENV,
    default_rel=DOC_METRICS_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
