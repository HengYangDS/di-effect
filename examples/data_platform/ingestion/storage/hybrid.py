"""Data-platform hybrid storage example.

Responsibility:
    Build A-share fundamentals payloads across database-shaped and object-store-shaped storage.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.ingestion.storage.hybrid``.
Boundary:
    Storage movement payloads only; database and object-store clients stay local doubles.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.ingestion._hybrid_storage.runner import _build_db_object_store_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_db_object_store_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.ingestion.storage.hybrid',
        main(),
        keys=(
            'object_to_db',
            'db_to_object',
        ),
    )
