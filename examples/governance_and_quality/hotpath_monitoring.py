"""Data map snapshot with hot path health extensions (PoC)."""

# ============================================================================
# Imports
# ============================================================================

from examples.governance_and_quality._hotpath_monitoring.pipeline import build_hot_path_health_spec
from examples.governance_and_quality._hotpath_monitoring.runner import (
    _build_hot_path_health_payload,
)
from examples.governance_and_quality._hotpath_monitoring.runner import _run_hot_path_health_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_hot_path_health_payload',
    'build_hot_path_health_spec',
]

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    result = _run_hot_path_health_poc()
    print('name:', result['name'])
    print('datasets:', result['datasets'])
    print('artifacts_dir:', result['artifacts_dir'])


if __name__ == '__main__':
    main()
