"""A-share high-frequency tick/snapshot example (optional)."""

# ============================================================================
# Imports
# ============================================================================

from examples.quant_scenarios._tick_snapshot.pipeline import build_a_share_tick_snapshot_poc
from examples.quant_scenarios._tick_snapshot.runner import build_a_share_tick_snapshot_payload
from examples.quant_scenarios._tick_snapshot.runner import run_a_share_tick_snapshot_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_a_share_tick_snapshot_payload',
    'build_a_share_tick_snapshot_poc',
    'run_a_share_tick_snapshot_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_a_share_tick_snapshot_payload()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
