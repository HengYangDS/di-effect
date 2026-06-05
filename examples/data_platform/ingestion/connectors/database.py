"""Data-platform database and stream connector example.

Responsibility:
    Build connector configuration payloads for database, stream, and message-queue adapters.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.ingestion.connectors.database``.
Boundary:
    Connector registration payloads only; provider connections use local doubles.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._database.demo import build_connector_demo

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return build_connector_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.connectors.database', main(), all_items=True
    )
