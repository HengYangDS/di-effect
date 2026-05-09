"""Data map snapshot with hot path health extensions (PoC)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.governance_and_quality._hotpath_monitoring.runner import _run_hot_path_health_poc

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _run_hot_path_health_poc()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.hotpath_monitoring',
        main(),
        keys=(
            'name',
            'datasets',
            'artifacts_dir',
        ),
    )
