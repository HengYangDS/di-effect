"""Tools Layer: Database and Stream Connectors.

Architecture Layer: Tools (Composition Utilities)
Tool: Connector factory functions for databases and streams
Reference: di-effect-db, di-effect-stream packages

Run: python -m examples.data_ingestion.database
"""

# ============================================================================
# Imports
# ============================================================================

from examples.data_ingestion._database.demo import build_connector_demo

# ============================================================================
# Exports
# ============================================================================

__all__ = ['build_connector_demo']

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_connector_demo()
    for key, value in payload.items():
        print(key, value)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
