"""A-share mid/low-frequency PIT example (three-statement fundamentals)."""

# ============================================================================
# Imports
# ============================================================================

from examples.quant_scenarios._fundamental_pit.pipeline import build_a_share_fundamental_pit_poc
from examples.quant_scenarios._fundamental_pit.runner import build_a_share_fundamental_payload
from examples.quant_scenarios._fundamental_pit.runner import run_a_share_fundamental_pit

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_a_share_fundamental_payload',
    'build_a_share_fundamental_pit_poc',
    'run_a_share_fundamental_pit',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_a_share_fundamental_payload()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
