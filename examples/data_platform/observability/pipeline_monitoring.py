"""Pipeline monitoring and data-map snapshot example for A-share daily bars."""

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


def main() -> object:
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
