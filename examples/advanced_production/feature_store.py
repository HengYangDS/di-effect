"""Stage 5 feature store + ML PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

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
# Main
# ============================================================================


def main() -> None:
    payload = _build_stage5_feature_store_payload_summary()
    print('name:', payload['name'])
    print('training_rows:', payload['training_rows'])
    print('feature_rows:', payload['feature_rows'])
    print('online_rows:', payload['online_rows'])
    print('training_dataset_rows:', payload['training_dataset_rows'])
    print('quality_report:', payload['quality_report'])
    print('catalog_entries:', payload['catalog_entries'])
    print('lineage_edges:', payload['lineage_edges'])
    print('data_map_datasets:', payload['data_map_datasets'])
    print('data_map_lineage:', payload['data_map_lineage'])


if __name__ == '__main__':
    main()
