"""Data-platform feature-store reference example.

Responsibility:
    Build training, feature, online, quality, catalog, and lineage payloads for A-share features.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.feature_store.reference_pipeline``.
Boundary:
    Feature-store payload proof only; online serving and model registries stay outside support.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.feature_store._runtime.runner import (
    _build_feature_store_payload_summary,
)

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_feature_store_payload_summary()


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
