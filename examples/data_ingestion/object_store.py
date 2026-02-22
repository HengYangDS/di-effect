"""A-share object store ingestion PoC with stubbed S3/OSS/FTP clients."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_ingestion._object_store.pipeline import build_object_store_poc
from examples.data_ingestion._object_store.runner import build_object_store_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_object_store_payload',
    'build_object_store_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_object_store_payload()
    print('name:', payload['name'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
