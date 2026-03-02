"""Data map snapshot with hot path health extensions (PoC)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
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
# Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    """Emit a summary payload to console output.

    Args:
        payload: Summary payload to render.

    Notes:
        Private helper for example output.
    """
    output = ConsoleOutput('di-effect.examples.hotpath_monitoring')
    output.payload(payload, ('name', 'datasets', 'artifacts_dir'))


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return _run_hot_path_health_poc()


if __name__ == '__main__':
    _emit_summary(main())
