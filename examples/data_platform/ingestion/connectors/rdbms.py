"""Data-platform RDBMS ingestion example.

Responsibility:
    Build an A-share daily bars pipeline payload with warehouse-shaped and CSV sinks.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.ingestion.connectors.rdbms``.
Boundary:
    RDBMS ingestion graph payload only; database and warehouse writes stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._rdbms_connector.runner import _build_rdbms_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_rdbms_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.connectors.rdbms',
        main(),
        keys=(
            'name',
            'steps',
            'edges',
            'rows_in',
            'rows_out',
            'sinks_written',
        ),
        blocks=('mermaid',),
    )
