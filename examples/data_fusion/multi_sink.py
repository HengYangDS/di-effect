"""A-share multi-sink fan-out PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_fusion._multi_sink.pipeline import build_multi_sink_poc
from examples.data_fusion._multi_sink.runner import _build_multi_sink_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_multi_sink_payload',
    'build_multi_sink_poc',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_multi_sink_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_in:', payload['rows_in'])
    print('rows_out:', payload['rows_out'])
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
