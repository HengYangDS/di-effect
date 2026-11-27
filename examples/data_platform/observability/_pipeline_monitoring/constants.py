"""Constants for the pipeline monitoring example."""

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_NAME = "a_share_pipeline_monitoring"
DEFAULT_TRADE_DATE = "2026-01-02"
DATASET_ID = "ds://curated/a_share/daily_bars"
CATALOG_OWNER = "data-platform"
CATALOG_TIER = "silver"
RELEASE_VERSION = "2026.1"
SNAPSHOT_TIME = "2026-01-02T00:00:00"
MERGE_START_TS = "2026-01-02T09:00:00"
MERGE_END_TS = "2026-01-02T10:10:05"
MONITORING_SNAPSHOT_TIME = "2026-01-02T11:00:00"
RUNS_TOTAL = 10
RUNS_FAILED = 1
CHECKPOINT_TABLE = "a_share_daily_bars"
WATERMARK_JOB = "cdc"
WATERMARK_TABLE = "a_share_daily_bars"
