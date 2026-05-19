"""Commit message policy helpers.

Responsibility: Load Conventional Commit defaults from repository policy TOML.
Usage: Import policy constants from commit-message validation command surfaces.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    COMMIT_TYPES: tuple[str, ...]
    COMMIT_SUBJECT_MAX: int
    MR_TITLE_DRAFT_PREFIXES: tuple[str, ...]
    PROJECT_OVERRIDE_FILE: str

# ============================================================================
# Types and Constants
# ============================================================================

COMMIT_MESSAGE_POLICY_ENV = 'DI_EFFECT_COMMIT_MESSAGE_POLICY_PATH'
COMMIT_MESSAGE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/commit_message.toml')
COMMIT_MESSAGE_POLICY_PATH = COMMIT_MESSAGE_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'COMMIT_TYPES',
    'COMMIT_SUBJECT_MAX',
    'MR_TITLE_DRAFT_PREFIXES',
    'PROJECT_OVERRIDE_FILE',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    conventional = payload['conventional_commits']
    bind_string_tuple_fields(
        module_globals,
        conventional,
        section='conventional_commits',
        bindings=(
            ('COMMIT_TYPES', 'types'),
            ('MR_TITLE_DRAFT_PREFIXES', 'mr_title_draft_prefixes'),
        ),
        lower=True,
    )
    bind_int_fields(
        module_globals,
        conventional,
        section='conventional_commits',
        bindings=(('COMMIT_SUBJECT_MAX', 'subject_max', 1),),
    )
    bind_path_fields(
        module_globals,
        conventional,
        section='conventional_commits',
        bindings=(('PROJECT_OVERRIDE_FILE', 'project_override_file'),),
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=COMMIT_MESSAGE_POLICY_ENV,
    default_rel=COMMIT_MESSAGE_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
