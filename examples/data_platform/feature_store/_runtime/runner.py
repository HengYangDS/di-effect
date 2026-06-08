"""Payload builders for the feature-store reference example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.graph.lineage import LineageGraph
from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.catalog.core import Catalog
from di_effect_governance.catalog.core import CatalogEntry
from examples.data_platform.feature_store._model.constants import CATALOG_OWNER
from examples.data_platform.feature_store._model.constants import SNAPSHOT_TIME
from examples.data_platform.feature_store._model.data import sample_training_rows
from examples.data_platform.feature_store._workflow.pipeline import build_feature_store_spec
from examples.data_platform.feature_store._workflow.quality import build_quality_report
from examples.data_platform.feature_store._workflow.steps import build_factor_features
from examples.data_platform.feature_store._workflow.steps import build_training_dataset
from examples.data_platform.feature_store._workflow.steps import publish_online_features

# ============================================================================
# Private Helpers
# ============================================================================


def _build_feature_store_payload() -> dict[str, object]:
    """Build the feature-store payload."""
    spec = build_feature_store_spec()
    training_rows = sample_training_rows()
    feature_rows = build_factor_features(training_rows)
    online_rows = publish_online_features(feature_rows)
    training_dataset = build_training_dataset(feature_rows)
    quality_report = build_quality_report(feature_rows, training_dataset)

    snapshot = build_data_map_snapshot(spec, snapshot_time=SNAPSHOT_TIME)

    catalog = Catalog()
    for dataset in snapshot['datasets']:
        asset = DataAssetRef(
            name=str(dataset['id']),
            owner=str(dataset.get('owner') or CATALOG_OWNER),
        )
        entry = CatalogEntry(
            asset=asset,
            schema=dataset.get('schema'),
            metadata={
                'tier': dataset.get('tier'),
                'classification': dataset.get('classification'),
            },
        )
        catalog.register(entry)

    lineage = LineageGraph()
    for edge in snapshot['lineage']:
        lineage.add(edge['from'], edge['to'], metadata={'pipeline': spec.name})

    return {
        'name': spec.name,
        'training_rows': len(training_rows),
        'feature_rows': len(feature_rows),
        'online_rows': len(online_rows),
        'training_dataset_rows': len(training_dataset),
        'quality_report': quality_report,
        'catalog_entries': len(catalog.list_entries()),
        'lineage_edges': len(lineage.edges()),
        'data_map_datasets': len(snapshot['datasets']),
        'data_map_lineage': len(snapshot['lineage']),
    }


def _build_feature_store_payload_summary() -> dict[str, object]:
    """Build the feature-store payload summary."""
    payload = _build_feature_store_payload()
    payload['example_subject'] = 'feature_store'
    return payload
