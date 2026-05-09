"""Doc freshness policy helpers.

Responsibility: Load doc freshness defaults from policy TOML.
Usage: Import defaults in doc freshness checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.require_scalar import require_bool_like

# ============================================================================
# Types and Constants
# ============================================================================

DOC_FRESHNESS_POLICY_ENV = 'DI_EFFECT_DOC_FRESHNESS_POLICY_PATH'
DOC_FRESHNESS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_freshness.toml')
DOC_FRESHNESS_POLICY_PATH = DOC_FRESHNESS_POLICY_DEFAULT_PATH.as_posix()
DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG: object
DOC_FRESHNESS_DEFAULT_CHANGED_ONLY: object
DOC_FRESHNESS_DATE_PREFIX_LEN: object
_DEFAULT_PATH_BINDINGS = (('DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG', 'governance_config'),)
_DEFAULT_INT_BINDINGS = (('DOC_FRESHNESS_DATE_PREFIX_LEN', 'date_prefix_len', 1),)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> None:
    module_globals = globals()
    defaults = payload['defaults']
    bind_path_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=_DEFAULT_PATH_BINDINGS,
    )
    module_globals['DOC_FRESHNESS_DEFAULT_CHANGED_ONLY'] = require_bool_like(
        defaults['changed_only']
    )
    bind_int_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=_DEFAULT_INT_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_FRESHNESS_POLICY_ENV,
    default_rel=DOC_FRESHNESS_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
