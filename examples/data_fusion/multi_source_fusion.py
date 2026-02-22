"""Multi-source fusion PoC: A-share daily bars (RDBMS + CSV) -> DolphinDB + CSV."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_fusion._multi_source_fusion.pipeline import build_multi_source_poc
from examples.data_fusion._multi_source_fusion.runner import _build_multi_source_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_multi_source_payload',
    'build_multi_source_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_multi_source_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_fused:', payload['rows_fused'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print('faker_used:', payload['faker_used'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
