"""CLI config check policy helpers.

Responsibility: load CLI config check defaults from policy TOML.
Usage: import constants in package-owned CLI config checks.
Boundary: parse policy file with strict validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    CLI_CONFIG_REQUIRED_TOKENS: tuple[str, ...]
    CLI_CONFIG_ENTRYPOINT_TOKENS: tuple[str, ...]
    CLI_CONFIG_CYCLOPTS_REQUIRED_TOKENS: tuple[str, ...]
    CLI_CONFIG_SCRIPT_PATH_GUIDANCE: str
    CLI_CONFIG_DOC_PATH: str
    CLI_CONFIG_CACHE_ENABLE_ENV: str
    CLI_CONFIG_CACHE_PATH_ENV: str
    CLI_CONFIG_DEFAULT_CACHE_PATH: str
    CLI_CONFIG_CACHE_VERSION: int

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CONFIG_POLICY_ENV = 'DI_EFFECT_CLI_CONFIG_POLICY_PATH'
CLI_CONFIG_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/cli_config.toml')
CLI_CONFIG_POLICY_PATH = CLI_CONFIG_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'CLI_CONFIG_REQUIRED_TOKENS',
    'CLI_CONFIG_ENTRYPOINT_TOKENS',
    'CLI_CONFIG_CYCLOPTS_REQUIRED_TOKENS',
    'CLI_CONFIG_SCRIPT_PATH_GUIDANCE',
    'CLI_CONFIG_DOC_PATH',
    'CLI_CONFIG_CACHE_ENABLE_ENV',
    'CLI_CONFIG_CACHE_PATH_ENV',
    'CLI_CONFIG_DEFAULT_CACHE_PATH',
    'CLI_CONFIG_CACHE_VERSION',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict[str, object], payload: dict[str, object]) -> None:
    rules = mapping_or_empty(payload.get('rules'))
    bind_string_tuple_fields(
        namespace,
        rules,
        section='rules',
        bindings=(
            ('CLI_CONFIG_REQUIRED_TOKENS', 'required_tokens'),
            ('CLI_CONFIG_ENTRYPOINT_TOKENS', 'entrypoint_tokens'),
            ('CLI_CONFIG_CYCLOPTS_REQUIRED_TOKENS', 'cyclopts_required_tokens'),
        ),
    )
    bind_string_fields(
        namespace,
        rules,
        section='rules',
        bindings=(('CLI_CONFIG_SCRIPT_PATH_GUIDANCE', 'script_path_guidance'),),
    )
    bind_path_fields(
        namespace,
        rules,
        section='rules',
        bindings=(('CLI_CONFIG_DOC_PATH', 'doc_path'),),
    )

    cache = mapping_or_empty(payload.get('cache'))
    bind_string_fields(
        namespace,
        cache,
        section='cache',
        bindings=(
            ('CLI_CONFIG_CACHE_ENABLE_ENV', 'enable_env'),
            ('CLI_CONFIG_CACHE_PATH_ENV', 'path_env'),
        ),
    )
    bind_path_fields(
        namespace,
        cache,
        section='cache',
        bindings=(('CLI_CONFIG_DEFAULT_CACHE_PATH', 'default_path'),),
    )
    namespace['CLI_CONFIG_CACHE_VERSION'] = require_int(
        cache.get('version'),
        field='cache.version',
        minimum=0,
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=CLI_CONFIG_POLICY_ENV,
    default_rel=CLI_CONFIG_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
