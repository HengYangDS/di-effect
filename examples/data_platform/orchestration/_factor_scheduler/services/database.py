"""Database connection service for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

import time
from datetime import date
from typing import Any

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from examples._runtime.output import example_output
from examples.data_platform.orchestration._factor_scheduler.constants import DB_QUERY_SLEEP_S

# ============================================================================
# Public API
# ============================================================================


class DatabaseConnection:
    """Database connection for historical data.

    Simulates a target time-series database boundary. A promoted adapter slice would own connection
    pooling, retries, and query execution.
    """

    def __init__(self) -> None:
        """Initialize database connection."""
        self.connection_id = f"db_conn_{id(self)}"
        example_output("di-effect.examples.factor_scheduler").info(
            "[DatabaseConnection] Initialized: {connection_id}",
            connection_id=self.connection_id,
        )

    def query_ohlcv(
        self,
        universe: str,
        start_date: date,
        end_date: date,
    ) -> Result[str, dict[str, Any]]:
        """Query OHLCV (Open, High, Low, Close, Volume) data.

        Args:
            universe (str): Stock universe filter (e.g., 'hs300').
            start_date (date): Start date for historical data.
            end_date (date): End date for historical data.

        Returns:
            Result[str, dict[str, Any]]: OHLCV data payload or error message.

        Example:
            >>> db = DatabaseConnection()
            >>> result = db.query_ohlcv("hs300", date(2024, 1, 1), date(2024, 1, 15))
            >>> result.value["records"]
            300
        """
        example_output("di-effect.examples.factor_scheduler").info(
            "[DatabaseConnection] Query OHLCV: {universe} from {start} to {end}",
            universe=universe,
            start=start_date,
            end=end_date,
        )
        time.sleep(DB_QUERY_SLEEP_S)
        return Success(
            value={
                "universe": universe,
                "start_date": str(start_date),
                "end_date": str(end_date),
                "records": 300,
            }
        )
