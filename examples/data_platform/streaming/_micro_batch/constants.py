"""Constants for the micro-batch streaming example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.config.defaults import resolve_default_host
from di_effect_stdlib.config.env import get_env

# ============================================================================
# Types and Constants
# ============================================================================

ENV_PREFIX = "DI_EFFECT_EXAMPLE_MICRO_BATCH_STREAMING_"

# ============================================================================
# Private Helpers
# ============================================================================


def _env(key: str, default: object) -> object:
    """Read environment value."""
    return get_env(f"{ENV_PREFIX}{key}", default=default)


# ============================================================================
# Module State
# ============================================================================

PIPELINE_NAME = "a_share_micro_batch_streaming"
DEFAULT_HOST = resolve_default_host()
DEFAULT_TRADE_DATE = "2026-01-03"
FREQUENCY = "tick"
MODE = "incremental"
TRIGGER_TYPE = "event"
TRIGGER_SOURCE = "kafka"
TRIGGER_EVENT = "topic://a_share_ticks"
FRESHNESS_SLA_S = 60
DATASET_ID = "ds://pit/a_share/ticks_zipper"
RELEASE_VERSION = "2026.1"
KAFKA_BOOTSTRAP_ENV = "DI_EFFECT_IT_KAFKA_BOOTSTRAP"
KAFKA_BOOTSTRAP = get_env(KAFKA_BOOTSTRAP_ENV, default=f"{DEFAULT_HOST}:9092")
KAFKA_TOPICS = ["a_share_ticks"]
KAFKA_MAX_MESSAGES = 100
KAFKA_TIMEOUT_S = 1.0
KAFKA_VALUE_FORMAT = "json"
CHECKPOINT_STORE_TYPE = "redis"
CHECKPOINT_STORE_URI = _env(
    "CHECKPOINT_STORE_URI",
    f"redis://{DEFAULT_HOST}:6379/0",
)
CHECKPOINT_KEY = "a_share_ticks:offset"
CHECKPOINT_TABLE = "a_share_ticks"
WATERMARK_JOB = "stream"
WATERMARK_TABLE = "a_share_ticks"
MERGE_START_TS = "2026-01-03T09:00:00"
MERGE_END_TS = "2026-01-03T09:06:03"
RUNS_TOTAL = 2
RUNS_FAILED = 0
