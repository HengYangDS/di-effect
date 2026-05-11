"""Constants for the multi-source fusion example."""

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_NAME = 'a_share_daily_multi_source_fusion'
DEFAULT_TRADE_DATE = '2026-01-02'
DB_FILENAME = 'a_share_daily_bars.db'
CSV_FILENAME = 'a_share_daily_bars_vendor.csv'
SQL_RESOURCE_URI = 'res://di-effect/examples/sql/common/examples/market/daily_bars@v1'
FUSED_DDB_FILENAME = 'a_share_daily_bars_fused.json'
FUSED_CSV_FILENAME = 'a_share_daily_bars_fused.csv'
SINK_DATABASE = 'dfs://warehouse'
SINK_TABLE = 'a_share_daily_bars_fused'
