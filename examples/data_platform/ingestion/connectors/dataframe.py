"""DataFrame I/O helper example for CSV, Parquet, and Feather.

Subject: data-platform dataframe IO boundary. Reference: di-effect-data package.

Run: di-effect repo workflow data-platform examples
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._dataframe_io.demo import build_dataframe_io_demo

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return build_dataframe_io_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.connectors.dataframe', main(), all_items=True
    )
