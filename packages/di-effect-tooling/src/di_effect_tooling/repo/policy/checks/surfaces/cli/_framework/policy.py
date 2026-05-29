"""CLI framework policy helpers.

Responsibility: load CLI framework scan defaults from policy TOML.
Usage: import constants in CLI framework checks.
Boundary: parse policy file with strict validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    CLI_FRAMEWORK_DEFAULT_PATHS: tuple[str, ...]
    CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES: tuple[str, ...]
    CLI_FRAMEWORK_EXCLUDED_DIRS: tuple[str, ...]
    CLI_FRAMEWORK_ACTIVE_FRAMEWORK: str
    CLI_FRAMEWORK_ACTIVE_ADAPTER: str
    CLI_FRAMEWORK_CANDIDATE_FRAMEWORK: str
    CLI_FRAMEWORK_CANDIDATE_STATUS: str
    CLI_FRAMEWORK_MIGRATION_REQUIRES: tuple[str, ...]

# ============================================================================
# Types and Constants
# ============================================================================

CLI_FRAMEWORK_POLICY_ENV = 'DI_EFFECT_CLI_FRAMEWORK_POLICY_PATH'
CLI_FRAMEWORK_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/cli_framework.toml')
CLI_FRAMEWORK_POLICY_PATH = CLI_FRAMEWORK_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'CLI_FRAMEWORK_DEFAULT_PATHS',
    'CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES',
    'CLI_FRAMEWORK_EXCLUDED_DIRS',
    'CLI_FRAMEWORK_ACTIVE_FRAMEWORK',
    'CLI_FRAMEWORK_ACTIVE_ADAPTER',
    'CLI_FRAMEWORK_CANDIDATE_FRAMEWORK',
    'CLI_FRAMEWORK_CANDIDATE_STATUS',
    'CLI_FRAMEWORK_MIGRATION_REQUIRES',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict[str, object], payload: dict[str, object]) -> None:
    scan = cast(dict[str, object], payload['scan'])
    bind_path_tuple_fields(
        namespace,
        scan,
        section='scan',
        bindings=(
            ('CLI_FRAMEWORK_DEFAULT_PATHS', 'default_paths'),
            ('CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES', 'adapter_enforced_prefixes'),
        ),
    )
    bind_string_tuple_fields(
        namespace,
        scan,
        section='scan',
        bindings=(('CLI_FRAMEWORK_EXCLUDED_DIRS', 'excluded_dirs'),),
    )
    decision = cast(dict[str, object], payload['decision'])
    namespace['CLI_FRAMEWORK_ACTIVE_FRAMEWORK'] = require_string(
        decision.get('active_framework'),
        field='decision.active_framework',
    )
    namespace['CLI_FRAMEWORK_ACTIVE_ADAPTER'] = require_string(
        decision.get('active_adapter'),
        field='decision.active_adapter',
    )
    namespace['CLI_FRAMEWORK_CANDIDATE_FRAMEWORK'] = require_string(
        decision.get('candidate_framework'),
        field='decision.candidate_framework',
    )
    namespace['CLI_FRAMEWORK_CANDIDATE_STATUS'] = require_string(
        decision.get('candidate_status'),
        field='decision.candidate_status',
    )
    bind_string_tuple_fields(
        namespace,
        decision,
        section='decision',
        bindings=(('CLI_FRAMEWORK_MIGRATION_REQUIRES', 'migration_requires'),),
    )


# ============================================================================
# Module State
# ============================================================================

_default_policy_values = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=CLI_FRAMEWORK_POLICY_ENV,
    default_rel=CLI_FRAMEWORK_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
