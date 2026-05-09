"""Stage 3 streaming + PIT parity PoC (A-share micro-batch)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.advanced_production._streaming.runner import _build_stage3_streaming_payload_summary

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _build_stage3_streaming_payload_summary()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.streaming',
        main(),
        keys=(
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
