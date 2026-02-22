"""Multi-source fusion -> CDC/PIT zipper PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_fusion._multi_source_pit.pipeline import build_multi_source_pit_poc
from examples.data_fusion._multi_source_pit.runner import _build_multi_source_pit_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_multi_source_pit_payload',
    'build_multi_source_pit_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_multi_source_pit_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('cdc_events:', payload['cdc_events'])
    print('zipper_rows:', payload['zipper_rows'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print('faker_used:', payload['faker_used'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
