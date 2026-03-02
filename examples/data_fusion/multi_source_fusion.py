"""Multi-source fusion PoC: A-share daily bars (RDBMS + CSV) -> DolphinDB + CSV."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_fusion._multi_source_fusion.pipeline import build_multi_source_poc
from examples.data_fusion._multi_source_fusion.runner import _build_multi_source_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_multi_source_payload',
    'build_multi_source_poc',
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
    output = ConsoleOutput('di-effect.examples.multi_source_fusion')
    output.payload(
        payload,
        (
            'name',
            'steps',
            'edges',
            'rows_in',
            'rows_fused',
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
    return _build_multi_source_payload()


if __name__ == '__main__':
    _emit_summary(main())
