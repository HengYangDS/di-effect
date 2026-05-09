"""A-share fundamentals DB + object store ETL PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_ingestion._hybrid_storage.runner import _build_db_object_store_payload

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _build_db_object_store_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_ingestion.storage.hybrid',
        main(),
        keys=(
            'object_to_db',
            'db_to_object',
        ),
    )
