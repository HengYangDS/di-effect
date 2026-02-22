"""Tools Layer: DataFrame I/O Utilities.

Architecture Layer: Tools (Composition Utilities)
Tool: DataFrame I/O helpers for CSV, Parquet, Feather
Reference: di-effect-dataframe package

Run: python -m examples.data_ingestion.dataframe_io
"""

# ============================================================================
# Imports
# ============================================================================

from examples.data_ingestion._dataframe_io.demo import build_dataframe_io_demo

# ============================================================================
# Exports
# ============================================================================

__all__ = ['build_dataframe_io_demo']

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_dataframe_io_demo()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
