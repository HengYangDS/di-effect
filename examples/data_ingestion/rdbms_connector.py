"""A-share daily bars (RDBMS) -> DolphinDB + CSV ETL PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_ingestion._rdbms_connector.pipeline import build_rdbms_poc
from examples.data_ingestion._rdbms_connector.runner import _build_rdbms_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_rdbms_payload',
    'build_rdbms_poc',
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
    output = ConsoleOutput('di-effect.examples.data_ingestion.rdbms_connector')
    output.payload(
        payload,
        (
            'name',
            'steps',
            'edges',
            'rows_in',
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
    return _build_rdbms_payload()


if __name__ == '__main__':
    _emit_summary(main())
