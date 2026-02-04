"""Stage 2 governance + catalog + lineage PoC (A-share)."""

from typing import Dict
from typing import List
from typing import Mapping

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.data_map import filter_data_map_snapshot
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import Catalog
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.lineage import LineageGraph
from di_effect_governance.openlineage import openlineage_run_event


@step(
    name='curate_daily_bars',
    inputs=('ds://raw/a_share/daily_bars',),
    outputs=('ds://curated/a_share/daily_bars',),
    metadata={'schema.name': 'a_share_daily_bars', 'schema.version': '2'},
)
def curate_daily_bars(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    return rows


@step(
    name='publish_factor_mart',
    inputs=('ds://curated/a_share/daily_bars',),
    outputs=('ds://mart/a_share/factors',),
    metadata={'schema.name': 'a_share_factor_mart', 'schema.version': '1'},
)
def publish_factor_mart(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    return rows


def build_stage2_governance_payload() -> Dict[str, object]:
    spec = (
        pipeline(
            'a_share_stage2_governance',
            metadata={
                'catalog.owner': 'data-platform',
                'catalog.tier': 'gold',
                'governance.classification': 'internal',
                'release.version': '2026.1',
                'lineage.emit': True,
            },
        )
        .steps(curate_daily_bars, publish_factor_mart)
        .build()
    )
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-03T00:00:00')
    catalog = Catalog()
    for dataset in snapshot['datasets']:
        asset = DataAssetRef(
            name=str(dataset['id']),
            owner=str(dataset.get('owner') or 'unknown'),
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

    gold_only = filter_data_map_snapshot(snapshot, tier='gold')
    run_event = openlineage_run_event(
        'COMPLETE',
        run_id='run-2026-01-03',
        job_name=spec.name,
        inputs=('ds://raw/a_share/daily_bars',),
        outputs=('ds://mart/a_share/factors',),
    )

    return {
        'name': spec.name,
        'catalog_entries': len(catalog.list_entries()),
        'lineage_edges': len(lineage.edges()),
        'datasets': len(snapshot['datasets']),
        'gold_datasets': len(gold_only),
        'openlineage': run_event,
    }


def build_stage2_governance_payload_summary() -> Dict[str, object]:
    payload = build_stage2_governance_payload()
    payload['stage'] = 'stage2'
    return payload


if __name__ == '__main__':
    payload = build_stage2_governance_payload_summary()
    print('name:', payload['name'])
    print('catalog_entries:', payload['catalog_entries'])
    print('lineage_edges:', payload['lineage_edges'])
    print('datasets:', payload['datasets'])
    print('gold_datasets:', payload['gold_datasets'])
    print('openlineage:', payload['openlineage'])
