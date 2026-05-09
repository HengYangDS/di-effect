"""A-share minute bar pipeline (mid-frequency intraday features)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.quant_scenarios._minute_bars.runner import build_a_share_minute_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return build_a_share_minute_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary('di-effect.examples.minute_bars', main(), all_items=True)
