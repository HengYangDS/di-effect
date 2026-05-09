"""Tools Layer: Database and Stream Connectors.

Architecture Layer: Tools (Composition Utilities)
Tool: Connector factory functions for databases and streams
Reference: di-effect-adapters and di-effect-orchestration packages

Run: di-effect repo workflow data-platform examples
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_ingestion._database.demo import build_connector_demo

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return build_connector_demo()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_ingestion.connectors.database', main(), all_items=True
    )
