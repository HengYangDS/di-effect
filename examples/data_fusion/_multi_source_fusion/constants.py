"""Constants for the multi-source fusion example."""

# ============================================================================
# Config
# ============================================================================

PIPELINE_NAME = 'a_share_daily_multi_source_fusion'
DEFAULT_TRADE_DATE = '2026-01-02'
DB_FILENAME = 'a_share_daily_bars.db'
CSV_FILENAME = 'a_share_daily_bars_vendor.csv'
SQL_FILENAME = 'a_share_daily_bars.sql'
FUSED_DDB_FILENAME = 'a_share_daily_bars_fused.json'
FUSED_CSV_FILENAME = 'a_share_daily_bars_fused.csv'
SINK_DATABASE = 'dfs://warehouse'
SINK_TABLE = 'a_share_daily_bars_fused'
