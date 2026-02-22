"""A-share fundamentals DB + object store ETL PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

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
# Main
# ============================================================================


def main() -> None:
    payload = _build_db_object_store_payload()
    print('object_to_db:', payload['object_to_db'])
    print('db_to_object:', payload['db_to_object'])


if __name__ == '__main__':
    main()
