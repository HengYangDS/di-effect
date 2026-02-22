"""DolphinDB table -> memmap directory ETL PoC for low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_ingestion._dolphindb_timeseries.pipeline import build_dolphindb_memmap_poc
from examples.data_ingestion._dolphindb_timeseries.runner import _build_dolphindb_memmap_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_dolphindb_memmap_payload',
    'build_dolphindb_memmap_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_dolphindb_memmap_payload()
    if payload.get('skipped'):
        print('payload:', payload)
        return

    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('layout:', payload['layout'])
    print('files:', payload['files'])
    print('output_sum:', payload['output_sum'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
