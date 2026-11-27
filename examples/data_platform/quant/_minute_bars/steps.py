"""Pipeline steps for the minute bar example."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from di_effect_data.pipeline.dsl.steps import step
from examples.data_platform.quant._minute_bars.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(inputs=("minute_bars",), outputs=("minute_features",))
def compute_minute_features(rows: Iterable[Row]) -> list[Row]:
    """Compute minute-level VWAP features from minute bars."""
    grouped: dict[tuple[str, str], dict[str, float]] = {}
    for row in rows:
        symbol = str(row["symbol"])
        trade_date = _split_date(str(row["trade_dt"]))
        key = (trade_date, symbol)
        entry = grouped.setdefault(key, {"amount": 0.0, "volume": 0.0})
        entry["amount"] += float(row["amount"])
        entry["volume"] += float(row["volume"])

    output: list[Row] = []
    for (trade_date, symbol), stats in grouped.items():
        vwap = stats["amount"] / stats["volume"] if stats["volume"] else 0.0
        output.append(
            {
                "trade_date": trade_date,
                "symbol": symbol,
                "vwap": round(vwap, 6),
                "amount": round(stats["amount"], 2),
                "volume": round(stats["volume"], 2),
            }
        )
    return output


# ============================================================================
# Private Helpers
# ============================================================================


def _split_date(trade_dt: str) -> str:
    """Split date."""
    return trade_dt.split(" ", maxsplit=1)[0]
