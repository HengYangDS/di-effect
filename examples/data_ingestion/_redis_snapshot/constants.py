"""Constants for the Redis snapshot example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.config.env import get_env

# ============================================================================
# Config
# ============================================================================

ENV_PREFIX = 'DI_EFFECT_EXAMPLE_DATA_INGESTION_REDIS_SNAPSHOT_'


def _env(key: str, default: object) -> object:
    return get_env(f'{ENV_PREFIX}{key}', default=default)


PIPELINE_NAME = 'a_share_positions_redis_snapshot'
DEFAULT_TRADE_DATE = '2026-01-02'
REDIS_URI = _env('REDIS_URI', 'redis://host:6379/0')
REDIS_MATCH = _env('REDIS_MATCH', 'positions:*')
SNAPSHOT_FILENAME = _env('SNAPSHOT_FILENAME', 'redis_snapshot.json')
