"""Markdown lint policy helpers.

Responsibility: Load markdown lint defaults from policy TOML.
Usage: Import constants in markdown lint checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    MARKDOWN_LINT_NPX_PACKAGE: str
    MARKDOWN_LINT_CACHE_ENABLE_ENV: str
    MARKDOWN_LINT_CACHE_PATH_ENV: str
    MARKDOWN_LINT_DEFAULT_CACHE_PATH: str
    MARKDOWN_LINT_CACHE_VERSION: int
    MARKDOWN_LINT_RETIRED_CONFIG_PATHS: tuple[str, ...]
    MARKDOWN_LINT_SCOPED_OUTPUT_PATH: str

# ============================================================================
# Types and Constants
# ============================================================================

MARKDOWN_LINT_POLICY_ENV = 'DI_EFFECT_MARKDOWN_LINT_POLICY_PATH'
MARKDOWN_LINT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/markdown_lint.toml')
MARKDOWN_LINT_POLICY_PATH = MARKDOWN_LINT_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'MARKDOWN_LINT_NPX_PACKAGE',
    'MARKDOWN_LINT_CACHE_ENABLE_ENV',
    'MARKDOWN_LINT_CACHE_PATH_ENV',
    'MARKDOWN_LINT_DEFAULT_CACHE_PATH',
    'MARKDOWN_LINT_CACHE_VERSION',
    'MARKDOWN_LINT_RETIRED_CONFIG_PATHS',
    'MARKDOWN_LINT_SCOPED_OUTPUT_PATH',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    tool = payload['tool']
    bind_string_fields(
        module_globals,
        tool,
        section='tool',
        bindings=(('MARKDOWN_LINT_NPX_PACKAGE', 'npx_package'),),
    )

    cache = payload['cache']
    bind_string_fields(
        module_globals,
        cache,
        section='cache',
        bindings=(
            ('MARKDOWN_LINT_CACHE_ENABLE_ENV', 'enable_env'),
            ('MARKDOWN_LINT_CACHE_PATH_ENV', 'path_env'),
        ),
    )
    bind_path_fields(
        module_globals,
        cache,
        section='cache',
        bindings=(('MARKDOWN_LINT_DEFAULT_CACHE_PATH', 'default_path'),),
    )
    module_globals['MARKDOWN_LINT_CACHE_VERSION'] = require_int(
        cache['version'],
        field='cache.version',
        minimum=0,
    )

    scan = payload['scan']
    bind_path_tuple_fields(
        module_globals,
        scan,
        section='scan',
        bindings=(('MARKDOWN_LINT_RETIRED_CONFIG_PATHS', 'retired_config_paths'),),
    )

    scoped = payload['scoped']
    bind_path_fields(
        module_globals,
        scoped,
        section='scoped',
        bindings=(('MARKDOWN_LINT_SCOPED_OUTPUT_PATH', 'output_path'),),
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=MARKDOWN_LINT_POLICY_ENV,
    default_rel=MARKDOWN_LINT_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
