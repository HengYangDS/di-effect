"""Stage 3 streaming + PIT parity PoC (A-share micro-batch)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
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
# Private Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    output = ConsoleOutput('di-effect.examples.streaming')
    output.payload(
        payload,
        (
            'name',
            'batches',
            'zipper_rows',
            'parity',
            'checkpoint',
            'watermark',
            'monitoring',
            'trigger',
        ),
    )


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    return _build_stage3_streaming_payload_summary()


if __name__ == '__main__':
    _emit_summary(main())
