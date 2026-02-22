"""RDBMS CDC -> PIT (zipper) PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from examples.cdc_and_pit._cdc_to_pit.pipeline import build_cdc_pit_poc
from examples.cdc_and_pit._cdc_to_pit.runner import _build_cdc_pit_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_cdc_pit_payload',
    'build_cdc_pit_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_cdc_pit_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('zipper_rows:', payload['zipper_rows'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
