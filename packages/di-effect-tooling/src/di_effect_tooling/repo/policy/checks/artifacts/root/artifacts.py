"""Root artifacts policy helpers.

Responsibility: Load root-artifact detection patterns from policy TOML.
Usage: Import constants in root artifact checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    ROOT_ARTIFACTS: tuple[str, ...]
    ROOT_GLOBS: tuple[str, ...]
    ROOT_SQLITE_GLOBS: tuple[str, ...]
    ROOT_MEMORY_PLACEHOLDER_GLOBS: tuple[str, ...]
    ROOT_PRESERVE_FIRST_ARTIFACTS: tuple[str, ...]

# ============================================================================
# Types and Constants
# ============================================================================

ROOT_ARTIFACTS_POLICY_ENV = 'DI_EFFECT_ROOT_ARTIFACTS_POLICY_PATH'
ROOT_ARTIFACTS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/root_artifacts.toml')
ROOT_ARTIFACTS_POLICY_PATH = ROOT_ARTIFACTS_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'ROOT_ARTIFACTS',
    'ROOT_GLOBS',
    'ROOT_SQLITE_GLOBS',
    'ROOT_MEMORY_PLACEHOLDER_GLOBS',
    'ROOT_PRESERVE_FIRST_ARTIFACTS',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    root_table = payload['root']
    bind_string_tuple_fields(
        module_globals,
        root_table,
        section='root',
        bindings=(
            ('ROOT_ARTIFACTS', 'artifacts'),
            ('ROOT_GLOBS', 'globs'),
            ('ROOT_SQLITE_GLOBS', 'sqlite_globs'),
            ('ROOT_MEMORY_PLACEHOLDER_GLOBS', 'memory_placeholder_globs'),
        ),
    )
    module_globals['ROOT_PRESERVE_FIRST_ARTIFACTS'] = require_string_tuple(
        root_table.get('preserve_first_artifacts', []),
        field='root.preserve_first_artifacts',
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=ROOT_ARTIFACTS_POLICY_ENV,
    default_rel=ROOT_ARTIFACTS_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
