"""Stage 5 feature store + ML PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_dataeng.quality.core import DataQualityCheck
from di_effect_dataeng.quality.core import run_quality_checks
from di_effect_dataeng.transforms.runner import run_transforms
from di_effect_dataeng.transforms.step import TransformStep
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import Catalog
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.lineage import LineageGraph
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_stage5_feature_store_spec() -> PipelineSpec:
    """Build the stage 5 feature store pipeline spec."""
    return _build_stage5_feature_store_spec()


# ============================================================================
# Helpers
# ============================================================================


@step(
    name='build_training_snapshot',
    inputs=('ds://pit/a_share/daily_bars_zipper',),
    outputs=('ds://feature_store/a_share/training_snapshot',),
    metadata={'schema.name': 'a_share_training_snapshot', 'schema.version': '1'},
)
def _build_training_snapshot(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    return rows


@step(
    name='build_factor_features',
    inputs=('ds://feature_store/a_share/training_snapshot',),
    outputs=('ds://feature_store/a_share/factor_features',),
    metadata={'schema.name': 'a_share_factor_features', 'schema.version': '1'},
)
def _build_factor_features(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    return _build_features(rows)


@step(
    name='publish_online_features',
    inputs=('ds://feature_store/a_share/factor_features',),
    outputs=('ds://feature_store/a_share/online_features',),
    metadata={'schema.name': 'a_share_online_features', 'schema.version': '1'},
)
def _publish_online_features(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    latest = {}
    for row in rows:
        latest[row['symbol']] = row
    return list(latest.values())


@step(
    name='build_training_dataset',
    inputs=('ds://feature_store/a_share/factor_features',),
    outputs=('ds://feature_store/a_share/training_dataset',),
    metadata={'schema.name': 'a_share_training_dataset', 'schema.version': '1'},
)
def _build_training_dataset(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    training = []
    for row in rows:
        training.append(
            {
                'trade_date': row['trade_date'],
                'symbol': row['symbol'],
                'ret': row['ret'],
                'turnover': row['turnover'],
                'label': row.get('next_ret') or 0.0,
            }
        )
    return training


def _sample_training_rows() -> List[Row]:
    """Sample training rows."""
    return [
        {
            'trade_date': '2026-01-02',
            'symbol': '600000.SH',
            'open': 10.0,
            'close': 10.5,
            'volume': 1000.0,
            'next_ret': 0.012,
        },
        {
            'trade_date': '2026-01-02',
            'symbol': '000001.SZ',
            'open': 12.0,
            'close': 12.6,
            'volume': 800.0,
            'next_ret': -0.004,
        },
        {
            'trade_date': '2026-01-02',
            'symbol': '000002.SZ',
            'open': 8.8,
            'close': 9.1,
            'volume': 600.0,
            'next_ret': 0.006,
        },
    ]


def _build_features(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    """Build features."""

    def _add_return(items: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
        enriched = []
        for row in items:
            ret = float(row['close']) / float(row['open']) - 1.0
            enriched.append({**row, 'ret': round(ret, 6)})
        return enriched

    def _add_turnover(items: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
        enriched = []
        for row in items:
            turnover = float(row['close']) * float(row['volume'])
            enriched.append({**row, 'turnover': round(turnover, 2)})
        return enriched

    report = run_transforms(
        list(rows),
        (
            TransformStep('return', _add_return, metadata={'feature': 'ret'}),
            TransformStep('turnover', _add_turnover, metadata={'feature': 'turnover'}),
        ),
    )
    return report.output


def _build_quality_report(
    feature_rows: List[Mapping[str, object]],
    training_rows: List[Mapping[str, object]],
) -> dict:
    """Build quality report."""
    feature_checks = (
        DataQualityCheck('features.non_empty', lambda rows: len(rows) > 0, 'features empty'),
        DataQualityCheck(
            'features.ret_present',
            lambda rows: all(row.get('ret') is not None for row in rows),
            'feature return missing',
        ),
    )
    training_checks = (
        DataQualityCheck('training.non_empty', lambda rows: len(rows) > 0, 'training empty'),
        DataQualityCheck(
            'training.label_present',
            lambda rows: all(row.get('label') is not None for row in rows),
            'training label missing',
        ),
    )
    report = run_quality_checks(feature_rows, feature_checks)
    report = report.merge(run_quality_checks(training_rows, training_checks))
    return report.to_dict()


def _build_stage5_feature_store_spec() -> PipelineSpec:
    run_context = build_run_context(trade_date='2026-01-02')
    return (
        pipeline(
            'a_share_stage5_feature_store',
            metadata={
                'catalog.name': 'a_share_factor_features',
                'catalog.owner': 'ml-platform',
                'catalog.tier': 'gold',
                'dataset.id': 'ds://feature_store/a_share/factor_features',
                'quality.profile': 'ml_standard',
                'ownership.team': 'ml-platform',
                'obs.freshness_sla_s': 300,
                'lineage.emit': True,
                'release.version': '2026.1',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(
            _build_training_snapshot,
            _build_factor_features,
            _publish_online_features,
            _build_training_dataset,
        )
        .build()
    )


def _build_stage5_feature_store_payload() -> Dict[str, object]:
    spec = _build_stage5_feature_store_spec()
    training_rows = _sample_training_rows()
    feature_rows = _build_features(training_rows)
    online_rows = _publish_online_features(feature_rows)
    training_dataset = _build_training_dataset(feature_rows)
    quality_report = _build_quality_report(feature_rows, training_dataset)

    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-05T00:00:00')

    catalog = Catalog()
    for dataset in snapshot['datasets']:
        asset = DataAssetRef(
            name=str(dataset['id']),
            owner=str(dataset.get('owner') or 'ml-platform'),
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


def _build_stage5_feature_store_payload_summary() -> Dict[str, object]:
    payload = _build_stage5_feature_store_payload()
    payload['stage'] = 'stage5'
    return payload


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
