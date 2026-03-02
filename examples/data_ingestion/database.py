"""Tools Layer: Database and Stream Connectors.

Architecture Layer: Tools (Composition Utilities)
Tool: Connector factory functions for databases and streams
Reference: di-effect-db, di-effect-stream packages

Run: python -m examples.data_ingestion.database
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_ingestion._database.demo import build_connector_demo

# ============================================================================
# Exports
# ============================================================================

__all__ = ['build_connector_demo']

# ============================================================================
# Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    """Emit a summary payload to console output.

    Args:
        payload: Summary payload to render.

    Notes:
        Private helper for example output.
    """
    output = ConsoleOutput('di-effect.examples.data_ingestion.database')
    output.items(tuple(payload.items()))


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return build_connector_demo()


if __name__ == '__main__':
    _emit_summary(main())
