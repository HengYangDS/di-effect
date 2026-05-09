"""Tools env and compose layout constants.

Responsibility: own canonical tools env, compose, and direct-reference path constants.
Usage: import from config env checks and changed-scope orchestration.
Boundary: tools path constants only; env parsing patterns live in env_patterns.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.tool_stack.defaults as tool_stack_dbt_profile
import di_effect_tooling.repo.tool_stack.defaults as tool_stack_lineage_profile
import di_effect_tooling.repo.tool_stack.defaults as tool_stack_root_profile
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import TOOLS_ROOT_REL_PATH

# ============================================================================
# Types and Constants
# ============================================================================

TOOLS_COMPOSE_GLOBS = tool_stack_root_profile.TOOLS_COMPOSE_GLOBS
TOOLS_COMPOSE_ROOT = TOOLS_ROOT_REL_PATH
TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS = tool_stack_dbt_profile.TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS
TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS = (
    tool_stack_lineage_profile.TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS
)
TOOLS_ENV_EXAMPLE_PATH = TOOLS_ENV_EXAMPLE_REL_PATH
