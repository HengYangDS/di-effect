"""Constants for the CDC-to-PIT example."""

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_NAME = "a_share_daily_cdc_pit"
DEFAULT_TRADE_DATE = "2026-01-02"
RUN_ID = "run_2026-01-02_cdc"
DB_FILENAME = "a_share_cdc.db"
CDC_TABLE = "cdc_events"
SQL_RESOURCE_URI = "res://di-effect/examples/sql/common/examples/market/cdc-events@v1"
ZIPPER_FILENAME = "a_share_daily_bars_zipper.json"
CHECKPOINT_FILENAME = "cdc_checkpoint.json"
CHECKPOINT_KEY = "a_share_daily_bars:cdc"
SINK_DATABASE = "dfs://ods"
SINK_TABLE = "a_share_daily_bars_zipper"
