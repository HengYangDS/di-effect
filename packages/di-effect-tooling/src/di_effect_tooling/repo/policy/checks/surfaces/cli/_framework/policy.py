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
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes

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
)

if TYPE_CHECKING:
    CLI_FRAMEWORK_DEFAULT_PATHS: Tuple[str, ...]
    CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES: Tuple[str, ...]
    CLI_FRAMEWORK_EXCLUDED_DIRS: Tuple[str, ...]

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: Dict[str, object], payload: Dict[str, object]) -> None:
    scan = cast(Dict[str, object], payload['scan'])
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
