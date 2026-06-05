"""Binlog CDC -> PIT (zipper) PoC for the data platform DSL (multi-table)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.cdc_pit._binlog_realtime.runner import run_binlog_cdc_demo

# ============================================================================
# Main
# ============================================================================


def main() -> object:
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
