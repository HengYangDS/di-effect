"""Tools Layer: DataFrame I/O Utilities.

Architecture Layer: Tools (Composition Utilities)
Tool: DataFrame I/O helpers for CSV, Parquet, Feather
Reference: di-effect-data package

Run: di-effect repo workflow data-platform examples
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_ingestion._dataframe_io.demo import build_dataframe_io_demo

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return build_dataframe_io_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_ingestion.connectors.dataframe', main(), all_items=True
    )
