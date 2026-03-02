"""Binlog CDC -> PIT (zipper) PoC for the data platform DSL (multi-table)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.cdc_and_pit._binlog_realtime.pipeline import build_binlog_cdc_poc
from examples.cdc_and_pit._binlog_realtime.runner import _build_binlog_cdc_payload
from examples.cdc_and_pit._binlog_realtime.runner import run_binlog_cdc_demo

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_binlog_cdc_payload',
    'build_binlog_cdc_poc',
    'run_binlog_cdc_demo',
]

# ============================================================================
# Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    """Emit a summary payload to console output.

    Args:
        payload: Summary payload to render.

    Notes:
        Private helper for example output.
    """
    output = ConsoleOutput('di-effect.examples.binlog_realtime')
    output.kv('sinks_written', payload['sinks_written'])
    output.block(payload['mermaid'])


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return run_binlog_cdc_demo()


if __name__ == '__main__':
    _emit_summary(main())
