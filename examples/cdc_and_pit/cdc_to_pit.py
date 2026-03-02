"""RDBMS CDC -> PIT (zipper) PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.cdc_and_pit._cdc_to_pit.pipeline import build_cdc_pit_poc
from examples.cdc_and_pit._cdc_to_pit.runner import _build_cdc_pit_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_cdc_pit_payload',
    'build_cdc_pit_poc',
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
    output = ConsoleOutput('di-effect.examples.cdc_to_pit')
    output.payload(
        payload,
        (
            'name',
            'steps',
            'edges',
            'rows_in',
            'zipper_rows',
            'rows_out',
            'sinks_written',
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
    return _build_cdc_pit_payload()


if __name__ == '__main__':
    _emit_summary(main())
