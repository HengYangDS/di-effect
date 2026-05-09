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
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

DOC_SIZE_POLICY_ENV = 'DI_EFFECT_DOC_SIZE_POLICY_PATH'
DOC_SIZE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_size.toml')
DOC_SIZE_POLICY_PATH = DOC_SIZE_POLICY_DEFAULT_PATH.as_posix()
DOC_SIZE_SOFT_THRESHOLD: object
DOC_SIZE_HARD_THRESHOLD: object
DOC_SIZE_DEFAULT_MAX_JOBS: object
_THRESHOLD_BINDINGS = (
    ('DOC_SIZE_SOFT_THRESHOLD', 'soft', 1),
    ('DOC_SIZE_HARD_THRESHOLD', 'hard', 1),
    ('DOC_SIZE_DEFAULT_MAX_JOBS', 'default_max_jobs', 1),
)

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


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_SIZE_POLICY_ENV,
    default_rel=DOC_SIZE_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
