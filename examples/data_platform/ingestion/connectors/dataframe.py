"""Tools Layer: DataFrame I/O Utilities.

Architecture Layer: Tools (Composition Utilities)
Tool: DataFrame I/O helpers for CSV, Parquet, Feather
Reference: di-effect-data package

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
