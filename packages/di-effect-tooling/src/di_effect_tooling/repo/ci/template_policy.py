"""CI template consistency policy helpers.

Responsibility: Load CI template consistency scan/rule defaults from policy TOML.
Usage: Import constants in CI template consistency checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

CI_TEMPLATE_CONSISTENCY_POLICY_ENV = 'DI_EFFECT_CI_TEMPLATE_CONSISTENCY_POLICY_PATH'
CI_TEMPLATE_CONSISTENCY_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/ci_template_consistency.toml'
)
CI_TEMPLATE_CONSISTENCY_POLICY_PATH = CI_TEMPLATE_CONSISTENCY_POLICY_DEFAULT_PATH.as_posix()
CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH: object
CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH: object
CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS: object
_SCAN_PATH_BINDINGS = (
    ('CI_TEMPLATE_CONSISTENCY_GITHUB_TEMPLATE_PATH', 'github_template'),
    ('CI_TEMPLATE_CONSISTENCY_GITLAB_TEMPLATE_PATH', 'gitlab_template'),
)
_RULE_TOKEN_BINDINGS = (
    ('CI_TEMPLATE_CONSISTENCY_SHARED_REQUIRED_TOKENS', 'shared_required_tokens'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> None:
    module_globals = globals()
    bind_path_fields(
        module_globals,
        payload['scan'],
        section='scan',
        bindings=_SCAN_PATH_BINDINGS,
    )
    bind_string_tuple_fields(
        module_globals,
        payload['rules'],
        section='rules',
        bindings=_RULE_TOKEN_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=CI_TEMPLATE_CONSISTENCY_POLICY_ENV,
    default_rel=CI_TEMPLATE_CONSISTENCY_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
