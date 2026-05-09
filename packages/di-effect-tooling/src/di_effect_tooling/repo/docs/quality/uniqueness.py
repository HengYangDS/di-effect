"""Doc uniqueness policy helpers.

Responsibility: Load duplicate/near-duplicate scan defaults from policy TOML.
Usage: Import constants in doc uniqueness checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_float_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_pattern_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict

# ============================================================================
# Types and Constants
# ============================================================================

DOC_UNIQUENESS_POLICY_ENV = 'DI_EFFECT_DOC_UNIQUENESS_POLICY_PATH'
DOC_UNIQUENESS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_uniqueness.toml')
DOC_UNIQUENESS_POLICY_PATH = DOC_UNIQUENESS_POLICY_DEFAULT_PATH.as_posix()
DOC_UNIQUENESS_DEFAULT_ROOT: object
DOC_UNIQUENESS_DEFAULT_THRESHOLD: object
DOC_UNIQUENESS_DEFAULT_MAX_PAIRS: object
DOC_UNIQUENESS_MIN_LENGTH_RATIO: object
DOC_UNIQUENESS_SKIP_FILENAMES: object
DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS: object
DOC_UNIQUENESS_CODE_FENCE_RE: object
DOC_UNIQUENESS_LINK_RE: object
DOC_UNIQUENESS_SPACE_RE: object
_DEFAULT_PATH_BINDINGS = (('DOC_UNIQUENESS_DEFAULT_ROOT', 'root'),)
_DEFAULT_FLOAT_BINDINGS = (
    ('DOC_UNIQUENESS_DEFAULT_THRESHOLD', 'threshold', 0.0, 1.0),
    ('DOC_UNIQUENESS_MIN_LENGTH_RATIO', 'min_length_ratio', 0.0, 1.0),
)
_DEFAULT_INT_BINDINGS = (('DOC_UNIQUENESS_DEFAULT_MAX_PAIRS', 'max_pairs', 1),)
_FILTER_BINDINGS = (
    ('DOC_UNIQUENESS_SKIP_FILENAMES', 'skip_filenames'),
    ('DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS', 'skip_path_substrings'),
)
_PATTERN_BINDINGS = (
    ('DOC_UNIQUENESS_CODE_FENCE_RE', 'code_fence', re.DOTALL),
    ('DOC_UNIQUENESS_LINK_RE', 'link', 0),
    ('DOC_UNIQUENESS_SPACE_RE', 'space', 0),
)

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
    bind_float_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=_DEFAULT_FLOAT_BINDINGS,
    )
    bind_int_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=_DEFAULT_INT_BINDINGS,
    )

    bind_string_tuple_fields(
        module_globals,
        payload['filters'],
        section='filters',
        bindings=_FILTER_BINDINGS,
    )
    bind_pattern_fields(
        module_globals,
        payload['patterns'],
        section='patterns',
        bindings=_PATTERN_BINDINGS,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_UNIQUENESS_POLICY_ENV,
    default_rel=DOC_UNIQUENESS_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
