"""Doc anchors policy helpers.

Responsibility: Load doc anchor checker defaults and patterns from policy TOML.
Usage: Import constants in doc anchor checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_pattern_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_bool_like

# ============================================================================
# Types and Constants
# ============================================================================

DOC_ANCHORS_POLICY_ENV = 'DI_EFFECT_DOC_ANCHORS_POLICY_PATH'
DOC_ANCHORS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_anchors.toml')
DOC_ANCHORS_POLICY_PATH = DOC_ANCHORS_POLICY_DEFAULT_PATH.as_posix()
_DEFAULT_PATH_BINDINGS = (('DOC_ANCHORS_DEFAULT_ROOT', 'root'),)
_DEFAULT_EXCLUDE_DIR_BINDINGS = (('DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS', 'exclude_dirs'),)
_PATTERN_BINDINGS = (
    ('DOC_ANCHORS_HEADING_RE', 'heading', 0),
    ('DOC_ANCHORS_LINK_RE', 'link', 0),
    ('DOC_ANCHORS_CODE_FENCE_RE', 'code_fence', re.DOTALL),
)

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'DOC_ANCHORS_DEFAULT_ROOT',
    'DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE',
    'DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP',
    'DOC_ANCHORS_DEFAULT_ONLY_READMES',
    'DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS',
    'DOC_ANCHORS_HEADING_RE',
    'DOC_ANCHORS_LINK_RE',
    'DOC_ANCHORS_CODE_FENCE_RE',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict, payload: dict) -> None:
    module_globals = namespace
    defaults = payload['defaults']
    bind_path_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=_DEFAULT_PATH_BINDINGS,
    )
    module_globals['DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE'] = require_bool_like(
        defaults['include_archive']
    )
    module_globals['DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP'] = require_bool_like(
        defaults['include_translation_backup']
    )
    module_globals['DOC_ANCHORS_DEFAULT_ONLY_READMES'] = require_bool_like(defaults['only_readmes'])
    bind_string_tuple_fields(
        module_globals,
        defaults,
        section='defaults',
        bindings=_DEFAULT_EXCLUDE_DIR_BINDINGS,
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

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=DOC_ANCHORS_POLICY_ENV,
    default_rel=DOC_ANCHORS_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
