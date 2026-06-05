"""A-share minute bar pipeline (mid-frequency intraday features)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.quant._minute_bars.runner import build_a_share_minute_payload

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return build_a_share_minute_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary('di-effect.examples.minute_bars', main(), all_items=True)
