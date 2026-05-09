"""A-share high-frequency tick/snapshot example (optional)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.quant_scenarios._tick_snapshot.runner import build_a_share_tick_snapshot_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return build_a_share_tick_snapshot_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary('di-effect.examples.tick_snapshot', main(), all_items=True)
