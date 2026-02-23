"""Stage 1 monitoring + data map PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.advanced_production._monitoring.pipeline import build_stage1_monitoring_spec
from examples.advanced_production._monitoring.runner import _build_stage1_monitoring_payload_summary

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_stage1_monitoring_payload_summary',
    'build_stage1_monitoring_spec',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    output = ConsoleOutput('di-effect.examples.monitoring')
    output.payload(
        payload,
        (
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


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    return _build_stage1_monitoring_payload_summary()


if __name__ == '__main__':
    _emit_summary(main())
