"""Doc size policy helpers.

Responsibility: Load doc size thresholds and exemptions from policy TOML.
Usage: Import constants in doc size checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes

# ============================================================================
# Types and Constants
# ============================================================================

DOC_SIZE_POLICY_ENV = 'DI_EFFECT_DOC_SIZE_POLICY_PATH'
DOC_SIZE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_size.toml')
DOC_SIZE_POLICY_PATH = DOC_SIZE_POLICY_DEFAULT_PATH.as_posix()
_THRESHOLD_BINDINGS = (
    ('DOC_SIZE_SOFT_THRESHOLD', 'soft', 1),
    ('DOC_SIZE_HARD_THRESHOLD', 'hard', 1),
    ('DOC_SIZE_DEFAULT_MAX_JOBS', 'default_max_jobs', 1),
)

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DOC_SIZE_SOFT_THRESHOLD',
    'DOC_SIZE_HARD_THRESHOLD',
    'DOC_SIZE_DEFAULT_MAX_JOBS',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict, payload: dict) -> None:
    module_globals = namespace
    thresholds = payload['thresholds']
    bind_int_fields(
        module_globals,
        thresholds,
        section='thresholds',
        bindings=_THRESHOLD_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=DOC_SIZE_POLICY_ENV,
    default_rel=DOC_SIZE_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
