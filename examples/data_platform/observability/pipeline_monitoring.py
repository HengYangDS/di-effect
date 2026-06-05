"""Data-platform pipeline monitoring example.

Responsibility:
    Build monitoring, watermark, checkpoint, metrics, and data-map payloads for A-share bars.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.observability.pipeline_monitoring``.
Boundary:
    Observability payload proof only; metrics backends and alerting systems stay outside.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.observability._pipeline_monitoring.runner import (
    _build_pipeline_monitoring_payload_summary,
)

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_pipeline_monitoring_payload_summary()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.monitoring',
        main(),
        keys=(
            'name',
            'datasets',
            'lineage',
            'zipper_rows',
            'checkpoint',
            'watermark',
            'metrics',
            'monitoring',
        ),
    )
