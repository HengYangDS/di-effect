"""Stage 1 monitoring + data map PoC for A-share daily bars."""

# ============================================================================
# Imports
# ============================================================================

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
# Main
# ============================================================================


def main() -> None:
    payload = _build_stage1_monitoring_payload_summary()
    print('name:', payload['name'])
    print('datasets:', payload['datasets'])
    print('lineage:', payload['lineage'])
    print('zipper_rows:', payload['zipper_rows'])
    print('checkpoint:', payload['checkpoint'])
    print('watermark:', payload['watermark'])
    print('metrics:', payload['metrics'])
    print('monitoring:', payload['monitoring'])


if __name__ == '__main__':
    main()
