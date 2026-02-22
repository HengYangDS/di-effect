"""A-share daily bars (RDBMS) -> DolphinDB + CSV ETL PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_ingestion._rdbms_connector.pipeline import build_rdbms_poc
from examples.data_ingestion._rdbms_connector.runner import _build_rdbms_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_rdbms_payload',
    'build_rdbms_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_rdbms_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
