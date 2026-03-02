"""Stage 5 feature store + ML PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.advanced_production._feature_store.pipeline import build_stage5_feature_store_spec
from examples.advanced_production._feature_store.runner import (
    _build_stage5_feature_store_payload_summary,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_stage5_feature_store_payload_summary',
    'build_stage5_feature_store_spec',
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
    output = ConsoleOutput('di-effect.examples.feature_store')
    output.payload(
        payload,
        (
            'name',
            'training_rows',
            'feature_rows',
            'online_rows',
            'training_dataset_rows',
            'quality_report',
            'catalog_entries',
            'lineage_edges',
            'data_map_datasets',
            'data_map_lineage',
        ),
    )


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return _build_stage5_feature_store_payload_summary()


if __name__ == '__main__':
    _emit_summary(main())
