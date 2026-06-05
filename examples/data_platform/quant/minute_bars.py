"""Data-platform minute bar feature example.

Responsibility:
    Build an A-share minute-bar feature payload for intraday data.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.quant.minute_bars``.
Boundary:
    Feature payload construction only; source data and sink writes stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.quant._minute_bars.runner import build_a_share_minute_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return build_a_share_minute_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary('di-effect.examples.minute_bars', main(), all_items=True)
