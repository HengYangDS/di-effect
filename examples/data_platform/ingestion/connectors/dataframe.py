"""Data-platform dataframe I/O helper example.

Responsibility:
    Demonstrate CSV, Parquet, and Feather helper payloads across dataframe backends.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.ingestion.connectors.dataframe``.
Boundary:
    Dataframe I/O payload construction only; no filesystem or provider persistence is required.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._dataframe_io.demo import build_dataframe_io_demo

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return build_dataframe_io_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.connectors.dataframe', main(), all_items=True
    )
