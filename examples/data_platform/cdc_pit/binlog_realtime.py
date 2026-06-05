"""Data-platform binlog CDC example.

Responsibility:
    Build a multi-table binlog CDC payload with point-in-time zipper outputs.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.cdc_pit.binlog_realtime``.
Boundary:
    Binlog routing and zipper payload only; realtime services and provider sinks stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.cdc_pit._binlog_realtime.runner import run_binlog_cdc_demo

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return run_binlog_cdc_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.binlog_realtime',
        main(),
        keys=('sinks_written',),
        blocks=('mermaid',),
    )
