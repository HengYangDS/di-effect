"""Binlog CDC -> PIT (zipper) PoC for the data platform DSL (multi-table)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.cdc_and_pit._binlog_realtime.runner import run_binlog_cdc_demo

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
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
