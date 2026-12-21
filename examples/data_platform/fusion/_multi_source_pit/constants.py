"""Constants for the multi-source PIT example."""

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_NAME = "a_share_daily_multi_source_pit"
DEFAULT_TRADE_DATE = "2026-01-02"
RUN_ID = "run_2026-01-02_multi_source"
INGEST_TS = "2026-01-03T00:00:00"
DB_FILENAME = "a_share_daily_bars.db"
CSV_FILENAME = "a_share_daily_bars.csv"
SQL_RESOURCE_URI = "res://di-effect/examples/sql/common/examples/market/daily-bars@v1"
ZIPPER_FILENAME = "a_share_daily_bars_zipper.json"
CHECKPOINT_FILENAME = "cdc_checkpoint.json"
METRICS_FILENAME = "cdc_metrics.json"
SINK_DATABASE = "dfs://ods"
SINK_TABLE = "a_share_daily_bars_zipper"
