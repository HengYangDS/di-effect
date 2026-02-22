"""Stage 3 streaming + PIT parity PoC (A-share micro-batch)."""

# ============================================================================
# Imports
# ============================================================================

from examples.advanced_production._streaming.pipeline import build_stage3_streaming_spec
from examples.advanced_production._streaming.runner import _build_stage3_streaming_payload_summary

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_stage3_streaming_payload_summary',
    'build_stage3_streaming_spec',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_stage3_streaming_payload_summary()
    print('name:', payload['name'])
    print('batches:', payload['batches'])
    print('zipper_rows:', payload['zipper_rows'])
    print('parity:', payload['parity'])
    print('checkpoint:', payload['checkpoint'])
    print('watermark:', payload['watermark'])
    print('monitoring:', payload['monitoring'])
    print('trigger:', payload['trigger'])


if __name__ == '__main__':
    main()
