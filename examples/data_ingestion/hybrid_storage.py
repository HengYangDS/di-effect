"""A-share fundamentals DB + object store ETL PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.data_ingestion._hybrid_storage.pipeline import build_db_to_object_store_poc
from examples.data_ingestion._hybrid_storage.pipeline import build_object_store_to_db_poc
from examples.data_ingestion._hybrid_storage.runner import _build_db_object_store_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_db_object_store_payload',
    'build_db_to_object_store_poc',
    'build_object_store_to_db_poc',
]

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
    output = ConsoleOutput('di-effect.examples.data_ingestion.hybrid_storage')
    output.payload(payload, ('object_to_db', 'db_to_object'))


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return _build_db_object_store_payload()


if __name__ == '__main__':
    _emit_summary(main())
