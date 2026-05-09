"""Stage 1 monitoring + data map PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.advanced_production._monitoring.runner import _build_stage1_monitoring_payload_summary

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _build_stage1_monitoring_payload_summary()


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
