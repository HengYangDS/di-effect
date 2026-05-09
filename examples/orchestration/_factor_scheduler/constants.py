"""Constants for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_UNIVERSE = 'hs300'
DEFAULT_FACTORS = ['momentum_20d', 'value_bp', 'volatility_60d']
DEFAULT_LOOKBACK_DAYS = 60
DEFAULT_TARGET_DATE = date(2024, 1, 15)
CACHE_TTL_SECONDS = 86400
DB_QUERY_SLEEP_S = 0.1
UPLOAD_SLEEP_S = 0.05
CALCULATION_SLEEP_S = 0.2
PRINT_WIDTH = 70
