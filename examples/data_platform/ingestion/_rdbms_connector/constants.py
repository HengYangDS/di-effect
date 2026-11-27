"""Constants for the RDBMS connector example."""

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_NAME = "a_share_rdbms_to_ddb_csv"
DEFAULT_TRADE_DATE = "2026-01-02"
DB_FILENAME = "daily_prices.db"
SQL_RESOURCE_URI = "res://di-effect/examples/sql/common/examples/market/daily-prices@v1"
SINK_DDB_FILENAME = "a_share_daily_ddb.json"
SINK_CSV_FILENAME = "a_share_daily_curated.csv"
SINK_DATABASE = "dfs://warehouse"
SINK_TABLE = "a_share_daily"
