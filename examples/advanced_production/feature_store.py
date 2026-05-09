"""Stage 5 feature store + ML PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.advanced_production._feature_store.runtime.runner import (
    _build_stage5_feature_store_payload_summary,
)

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _build_stage5_feature_store_payload_summary()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.feature_store',
        main(),
        keys=(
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
