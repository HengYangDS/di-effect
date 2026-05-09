"""Runtime env layout constants.

Responsibility: own runtime env directory, filename, suffix, and literal-scan policy constants.
Usage: import from runtime-env layout checks and literal-path governance.
Boundary: runtime-env paths only; regex patterns live in env_patterns.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL

# ============================================================================
# Types and Constants
# ============================================================================

RUNTIME_ENV_DIR = Path('.config/env')
RUNTIME_CONDA_DIR = RUNTIME_ENV_DIR / 'conda'
RUNTIME_ENV_FILENAME = 'environment.yml'
RUNTIME_ENV_EXAMPLE_GLOB = '.env.*.example'
RUNTIME_ENV_EXAMPLE_SUFFIX = '.example'
RUNTIME_ENV_LOCAL_SUFFIX = '.local'
RUNTIME_ENV_MACHINE_PATH_PATTERNS = (
    re.compile(r'(?<![A-Za-z0-9_])(?:[A-Za-z]:[\\/](?:Users|Documents and Settings)[\\/][^\s"`]+)'),
    re.compile(r'(?<![A-Za-z0-9_:/])/(?:Users|home)/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._~/-]+)?'),
)
DEPRECATED_RUNTIME_ENV_KEY_PREFIXES = ('DI_EFFECT_WORK_TRACKING_OPS_',)
RUNTIME_ENV_PATH_LITERAL_SCAN_DIRS = (
    Path('packages'),
    Path('examples'),
)
RUNTIME_ENV_PATH_LITERAL_ALLOWED_FILES = frozenset(
    {
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/env/'),
    }
)
RUNTIME_ENV_PATH_LITERALS = (
    TOOLS_ENV_LOCAL_REL,
    TOOLS_ENV_EXAMPLE_REL,
    INTEGRATION_ENV_LOCAL_REL,
    INTEGRATION_ENV_EXAMPLE_REL,
)
RUNTIME_ENV_LITERAL_POLICY_KEY = 'runtime_env'
