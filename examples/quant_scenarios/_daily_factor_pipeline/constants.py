"""Constants for the quant daily factor pipeline example.

Responsibility: Shared paths and configuration constants.
Usage: Imported by example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_db.script_paths import build_script_path
from di_effect_db.script_paths import build_sql_script_path

# ============================================================================
# Config
# ============================================================================

TABLE_NAME = 'a_share_daily'
CHECKPOINT_KEY = 'a_share_daily_snapshot'
ZIPPER_STATE_KEY = 'a_share_daily_zipper_state'
BASE_DIR = Path(__file__).resolve().parents[1]
SQL_PATH = BASE_DIR / build_sql_script_path('a_share_daily.sql')
DOS_PATH = BASE_DIR / build_script_path('scripts', 'quant_factor_daily.dos')
REPO_ROOT = BASE_DIR.parents[1]
ENV_FALLBACK_FILES = (
    REPO_ROOT / '.config' / 'env' / 'integration' / '.env.integration.local',
    REPO_ROOT / '.config' / 'env' / 'integration' / '.env.integration.example',
    REPO_ROOT / '.env.integration.local',
    REPO_ROOT / '.env.integration.example',
)
ENV_REQUIRED_MYSQL = (
    'DI_EFFECT_IT_MYSQL_HOST',
    'DI_EFFECT_IT_MYSQL_USER',
    'DI_EFFECT_IT_MYSQL_PASSWORD',
    'DI_EFFECT_IT_MYSQL_DATABASE',
)
