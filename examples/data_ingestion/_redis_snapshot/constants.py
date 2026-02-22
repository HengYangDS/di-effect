"""Constants for the Redis snapshot example."""

# ============================================================================
# Config
# ============================================================================

PIPELINE_NAME = 'a_share_positions_redis_snapshot'
DEFAULT_TRADE_DATE = '2026-01-02'
REDIS_URI = 'redis://localhost:6379/0'
REDIS_MATCH = 'positions:*'
SNAPSHOT_FILENAME = 'redis_snapshot.json'
