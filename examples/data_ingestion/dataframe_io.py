"""Tools Layer: DataFrame I/O Utilities.

Architecture Layer: Tools (Composition Utilities)
Tool: DataFrame I/O helpers for CSV, Parquet, Feather
Reference: di-effect-dataframe package

Run: python -m examples.data_ingestion.dataframe_io
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from examples._shared.output import ExampleOutput
from examples.data_ingestion._dataframe_io.demo import build_dataframe_io_demo

# ============================================================================
# Exports
# ============================================================================

__all__ = ['build_dataframe_io_demo']

# ============================================================================
# Private Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    output = ExampleOutput('di-effect.examples.data_ingestion.dataframe_io')
    output.items(tuple(payload.items()))


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    return build_dataframe_io_demo()


if __name__ == '__main__':
    _emit_summary(main())
