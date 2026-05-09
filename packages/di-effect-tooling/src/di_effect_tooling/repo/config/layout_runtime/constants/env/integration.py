"""Integration env and compose layout constants.

Responsibility: own canonical integration env and compose paths.
Usage: import from config env integration checks and changed-scope orchestration.
Boundary: integration path constants only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.tool_stack.defaults import INTEGRATION_COMPOSE_REL_PATH

# ============================================================================
# Types and Constants
# ============================================================================

INTEGRATION_ENV_EXAMPLE_PATH = INTEGRATION_ENV_EXAMPLE_REL_PATH
INTEGRATION_COMPOSE_PATH = INTEGRATION_COMPOSE_REL_PATH
