"""Multi-source fusion -> CDC/PIT zipper PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_fusion._multi_source_pit.pipeline import build_multi_source_pit_poc
from examples.data_fusion._multi_source_pit.runner import _build_multi_source_pit_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_multi_source_pit_payload',
    'build_multi_source_pit_poc',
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
    output = ConsoleOutput('di-effect.examples.multi_source_pit')
    output.payload(
        payload,
        (
            'name',
            'steps',
            'edges',
            'rows_in',
            'cdc_events',
            'zipper_rows',
            'rows_out',
            'sinks_written',
            'faker_used',
        ),
    )
    output.block(payload['mermaid'])


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return _build_multi_source_pit_payload()


if __name__ == '__main__':
    _emit_summary(main())
