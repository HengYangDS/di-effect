"""Repository environment path constants.

Responsibility: Define canonical tracked tools and integration env file paths.
Usage: Import env path constants from di_effect_tooling.repo.env.paths.
Boundary: Constants only; no filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

CONFIG_ENV_DIR_REL_PATH = Path('.config') / 'env'
TOOLS_ENV_REL_DIR_PATH = CONFIG_ENV_DIR_REL_PATH / 'tools'
TOOLS_ENV_LOCAL_REL_PATH = TOOLS_ENV_REL_DIR_PATH / '.env.tools.local'
TOOLS_ENV_EXAMPLE_REL_PATH = TOOLS_ENV_REL_DIR_PATH / '.env.tools.example'
INTEGRATION_ENV_REL_DIR_PATH = CONFIG_ENV_DIR_REL_PATH / 'integration'
INTEGRATION_ENV_LOCAL_REL_PATH = INTEGRATION_ENV_REL_DIR_PATH / '.env.integration.local'
INTEGRATION_ENV_EXAMPLE_REL_PATH = INTEGRATION_ENV_REL_DIR_PATH / '.env.integration.example'
TOOLS_ENV_LOCAL_REL = TOOLS_ENV_LOCAL_REL_PATH.as_posix()
TOOLS_ENV_EXAMPLE_REL = TOOLS_ENV_EXAMPLE_REL_PATH.as_posix()
INTEGRATION_ENV_LOCAL_REL = INTEGRATION_ENV_LOCAL_REL_PATH.as_posix()
INTEGRATION_ENV_EXAMPLE_REL = INTEGRATION_ENV_EXAMPLE_REL_PATH.as_posix()
