"""Data-platform tick and snapshot feature example.

Responsibility:
    Build an A-share tick/snapshot microstructure feature payload.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.quant.tick_snapshot``.
Boundary:
    Optional local payload proof only; high-frequency source adapters stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.quant._tick_snapshot.runner import build_a_share_tick_snapshot_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return build_a_share_tick_snapshot_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary('di-effect.examples.tick_snapshot', main(), all_items=True)
