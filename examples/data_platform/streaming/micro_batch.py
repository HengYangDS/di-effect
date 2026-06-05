"""Data-platform streaming micro-batch example.

Responsibility:
    Build a streaming micro-batch payload with PIT parity, checkpoint, watermark, and trigger facts.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.streaming.micro_batch``.
Boundary:
    Local streaming payload proof only; brokers and stream processors stay simulated.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.streaming._micro_batch.runner import (
    _build_micro_batch_streaming_payload_summary,
)

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_micro_batch_streaming_payload_summary()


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
