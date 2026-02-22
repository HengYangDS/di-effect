"""A-share positions snapshot (Redis) -> JSON file PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_ingestion._redis_snapshot.pipeline import build_redis_snapshot_poc
from examples.data_ingestion._redis_snapshot.runner import _build_redis_snapshot_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_redis_snapshot_payload',
    'build_redis_snapshot_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_redis_snapshot_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_out:', payload['rows_out'])
    print('snapshot_keys:', payload['snapshot_keys'])
    print('sink_written:', payload['sink_written'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
