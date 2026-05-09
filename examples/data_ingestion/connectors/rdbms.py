"""A-share daily bars (RDBMS) -> DolphinDB + CSV ETL PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_ingestion._rdbms_connector.runner import _build_rdbms_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _build_rdbms_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_ingestion.connectors.rdbms',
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
