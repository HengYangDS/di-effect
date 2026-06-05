"""Data-platform fundamental PIT example.

Responsibility:
    Build an A-share fundamentals point-in-time payload with factor, backtest, and sink summaries.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.quant.fundamental_pit``.
Boundary:
    Local PIT and factor payload proof only; provider engines and registries stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.quant._fundamental_pit.runner import build_a_share_fundamental_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return build_a_share_fundamental_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary('di-effect.examples.fundamental_pit', main(), all_items=True)
