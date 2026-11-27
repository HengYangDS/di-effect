"""Pipeline steps for the RDBMS connector example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import step
from examples.data_platform.ingestion._rdbms_connector.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(name="transform_bars", inputs=("bars_raw",), outputs=("bars_curated",))
def transform_bars(rows: list[Row]) -> list[Row]:
    """Transform raw bars into curated rows."""
    return [
        {
            "trade_date": row["trade_date"],
            "symbol": row["symbol"],
            "open": row["open"],
            "close": row["close"],
            "ret": round(float(row["close"]) / float(row["open"]) - 1.0, 6),
        }
        for row in rows
    ]
