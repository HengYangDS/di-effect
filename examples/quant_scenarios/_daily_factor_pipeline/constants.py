"""Constants for the quant daily factor pipeline example.

Responsibility: Shared paths and configuration constants.
Usage: Imported by example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from pathlib import Path

# ============================================================================
# Config
# ============================================================================

_ENV_MODULE = import_module('di_effect_tooling.repo.env')
INTEGRATION_ENV_EXAMPLE_REL_PATH = _ENV_MODULE.INTEGRATION_ENV_EXAMPLE_REL_PATH
INTEGRATION_ENV_LOCAL_REL_PATH = _ENV_MODULE.INTEGRATION_ENV_LOCAL_REL_PATH

TABLE_NAME = 'a_share_daily'
CHECKPOINT_KEY = 'a_share_daily_snapshot'
ZIPPER_STATE_KEY = 'a_share_daily_zipper_state'
BASE_DIR = Path(__file__).resolve().parents[1]
SQL_RESOURCE_URI = 'res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1'
DOS_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/quant_scenarios/quant_factor_daily@v1'
REPO_ROOT = BASE_DIR.parents[1]
ENV_FALLBACK_FILES = (
    REPO_ROOT / INTEGRATION_ENV_LOCAL_REL_PATH,
    REPO_ROOT / INTEGRATION_ENV_EXAMPLE_REL_PATH,
)
ENV_REQUIRED_MYSQL = (
    'DI_EFFECT_IT_MYSQL_HOST',
    'DI_EFFECT_IT_MYSQL_USER',
    'DI_EFFECT_IT_MYSQL_PASSWORD',
    'DI_EFFECT_IT_MYSQL_DATABASE',
)
