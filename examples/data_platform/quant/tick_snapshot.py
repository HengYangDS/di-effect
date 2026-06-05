"""A-share high-frequency tick/snapshot example (optional)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.quant._tick_snapshot.runner import build_a_share_tick_snapshot_payload

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return build_a_share_tick_snapshot_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary('di-effect.examples.tick_snapshot', main(), all_items=True)
