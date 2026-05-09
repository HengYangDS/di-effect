"""Constants for the quant daily factor pipeline example.

Responsibility: Shared paths and configuration constants.
Usage: Imported by example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

# ============================================================================
# Private Helpers
# ============================================================================


def _load_tooling_env_module() -> object:
    """Load tooling env constants without static cross-layer imports."""
    try:
        return importlib.import_module('di_effect_tooling.repo.support.env.paths')
    except Exception:
        return None


def _resolve_integration_env_rel(name: str, file_name: str) -> str:
    """Resolve integration env relative path from tooling constants with fallback."""
    module = _load_tooling_env_module()
    if module is not None:
        value = str(getattr(module, name, '') or '').strip()
        if value:
            return value
    return '{}/{}'.format((Path('.config') / 'env' / 'integration').as_posix(), file_name)


# ============================================================================
# Module State
# ============================================================================

INTEGRATION_ENV_LOCAL_REL = _resolve_integration_env_rel(
    'INTEGRATION_ENV_LOCAL_REL',
    '.env.integration.local',
)
INTEGRATION_ENV_EXAMPLE_REL = _resolve_integration_env_rel(
    'INTEGRATION_ENV_EXAMPLE_REL',
    '.env.integration.example',
)
TABLE_NAME = 'a_share_daily'
CHECKPOINT_KEY = 'a_share_daily_snapshot'
ZIPPER_STATE_KEY = 'a_share_daily_zipper_state'
BASE_DIR = Path(__file__).resolve().parents[1]
SQL_RESOURCE_URI = 'res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1'
DOS_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/quant_scenarios/quant_factor_daily@v1'
REPO_ROOT = BASE_DIR.parents[1]
ENV_FALLBACK_FILES = (
    REPO_ROOT / INTEGRATION_ENV_LOCAL_REL,
    REPO_ROOT / INTEGRATION_ENV_EXAMPLE_REL,
)
ENV_REQUIRED_MYSQL = (
    'DI_EFFECT_IT_MYSQL_HOST',
    'DI_EFFECT_IT_MYSQL_USER',
    'DI_EFFECT_IT_MYSQL_PASSWORD',
    'DI_EFFECT_IT_MYSQL_DATABASE',
)
