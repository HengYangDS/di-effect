"""A-share minute bar pipeline (mid-frequency intraday features)."""

# ============================================================================
# Imports
# ============================================================================

from examples.quant_scenarios._minute_bars.pipeline import build_a_share_minute_poc
from examples.quant_scenarios._minute_bars.runner import build_a_share_minute_payload
from examples.quant_scenarios._minute_bars.runner import run_a_share_minute_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_a_share_minute_payload',
    'build_a_share_minute_poc',
    'run_a_share_minute_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_a_share_minute_payload()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
