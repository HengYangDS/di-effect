"""Data map snapshot with hot-path health extensions."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.observability._hot_path_health.runner import (
    _run_hot_path_health_reference,
)

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return _run_hot_path_health_reference()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.data_platform.observability.hot_path_health',
        main(),
        keys=(
            'name',
            'datasets',
            'artifacts_dir',
        ),
    )
