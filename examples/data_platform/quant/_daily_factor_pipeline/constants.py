"""Constants for the quant daily factor pipeline example.

Responsibility: Shared paths and configuration constants. Usage: Imported by example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.data_platform._runtime._runtime_environment import REPO_ROOT

# ============================================================================
# Module State
# ============================================================================

INTEGRATION_ENV_REL = "tools/integration/integration.env"
INTEGRATION_COMPOSE_REL = "tools/integration/docker-compose.integration.yml"
INTEGRATION_STACK_UP = (
    f"docker compose --env-file {INTEGRATION_ENV_REL} -f {INTEGRATION_COMPOSE_REL} up -d --wait"
)
TABLE_NAME = "a_share_daily"
CATALOG_OWNER = "quant-research"
OWNERSHIP_TEAM = "quant-research"
CHECKPOINT_KEY = "a_share_daily_snapshot"
ZIPPER_STATE_KEY = "a_share_daily_zipper_state"
SQL_RESOURCE_URI = "res://di-effect/examples/sql/common/examples/quant-scenarios/a-share-daily@v1"
DOS_RESOURCE_URI = "res://di-effect/examples/ddb/examples/quant-scenarios/quant-factor-daily@v1"
ENSURE_TABLE_RESOURCE_URI = "res://di-effect/examples/ddb/examples/quant-scenarios/ensure-table@v1"
RESET_TABLE_RESOURCE_URI = "res://di-effect/examples/ddb/examples/quant-scenarios/reset-table@v1"
ENV_FALLBACK_FILE = REPO_ROOT / INTEGRATION_ENV_REL
ENV_REQUIRED_MYSQL = (
    "DI_EFFECT_IT_MYSQL_HOST",
    "DI_EFFECT_IT_MYSQL_USER",
    "DI_EFFECT_IT_MYSQL_PASSWORD",
    "DI_EFFECT_IT_MYSQL_DATABASE",
)
