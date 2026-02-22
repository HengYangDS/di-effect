"""Stage 2 governance + catalog + lineage PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping

from di_effect_data.bi import build_bi_contract
from di_effect_data.data_api import data_api_contract_from_spec
from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.data_map import filter_data_map_snapshot
from di_effect_data.data_map import index_data_map_snapshot
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_governance.access import AccessPolicy
from di_effect_governance.access import AccessRule
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.catalog import Catalog
from di_effect_governance.catalog import CatalogEntry
from di_effect_governance.data_map import build_data_map_view
from di_effect_governance.datahub import build_datahub_catalog_payload
from di_effect_governance.lineage import LineageGraph
from di_effect_governance.openlineage import openlineage_run_event
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Public API
# ============================================================================


def build_stage2_governance_spec() -> PipelineSpec:
    """Build the stage 2 governance pipeline spec."""
    return _build_stage2_governance_spec()


# ============================================================================
# Helpers
# ============================================================================


@step(
    name='curate_daily_bars',
    inputs=('ds://raw/a_share/daily_bars',),
    outputs=('ds://curated/a_share/daily_bars',),
    metadata={'schema.name': 'a_share_daily_bars', 'schema.version': '2'},
)
def _curate_daily_bars(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    return rows


@step(
    name='publish_factor_mart',
    inputs=('ds://curated/a_share/daily_bars',),
    outputs=('ds://mart/a_share/factors',),
    metadata={'schema.name': 'a_share_factor_mart', 'schema.version': '1'},
)
def _publish_factor_mart(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    return rows


def _build_stage2_governance_spec() -> PipelineSpec:
    run_context = build_run_context(trade_date='2026-01-03')
    return (
        pipeline(
            'a_share_stage2_governance',
            metadata={
                'catalog.name': 'a_share_factor_mart',
                'catalog.owner': 'data-platform',
                'catalog.tier': 'gold',
                'dataset.id': 'ds://mart/a_share/factors',
                'bi.model': 'a_share_factor_mart',
                'bi.metrics': ['ret', 'zscore'],
                'bi.workspace': 'quant-research',
                'governance.classification': 'internal',
                'governance.region': 'cn-hk',
                'quality.profile': 'bi',
                'ownership.team': 'data-platform',
                'ownership.contact': '#oncall-data',
                'workload.class': 'batch',
                'sla.max_duration_s': 2,
                'obs.freshness_sla_s': 300,
                'release.version': '2026.1',
                'lineage.emit': True,
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(_curate_daily_bars, _publish_factor_mart)
        .build()
    )


def _build_stage2_governance_payload() -> Dict[str, object]:
    spec = _build_stage2_governance_spec()
    bi_contract = build_bi_contract(spec.metadata).to_dict()
    data_api_contract = data_api_contract_from_spec(spec).to_dict()
    snapshot = build_data_map_snapshot(spec, snapshot_time='2026-01-03T00:00:00')
    data_map_index = index_data_map_snapshot(snapshot)
    data_map_search = filter_data_map_snapshot(snapshot, tier='gold')
    access_policy = AccessPolicy(
        allow=(
            AccessRule(
                allow=True,
                roles=('viewer',),
                tiers=('gold',),
                classifications=('internal',),
                regions=('cn-hk',),
            ),
        ),
        default_allow=False,
    )
    data_map_view = build_data_map_view(
        snapshot,
        role='viewer',
        actor='analyst',
        access_policy=access_policy,
        env='prod',
        redaction_keys=('ownership.contact',),
    )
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

    datahub_payloads = [
        build_datahub_catalog_payload(entry, platform='dolphindb', env='PROD')
        for entry in catalog.list_entries()
    ]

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
        'bi_contract': bi_contract,
        'data_api_contract': data_api_contract,
        'catalog_entries': len(catalog.list_entries()),
        'lineage_edges': len(lineage.edges()),
        'datasets': len(snapshot['datasets']),
        'gold_datasets': len(gold_only),
        'data_map_index_size': len(data_map_index),
        'data_map_search_count': len(data_map_search),
        'data_map_view': data_map_view.view,
        'data_map_events': data_map_view.events,
        'datahub_payloads': datahub_payloads,
        'openlineage': run_event,
    }


def _build_stage2_governance_payload_summary() -> Dict[str, object]:
    payload = _build_stage2_governance_payload()
    payload['stage'] = 'stage2'
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_stage2_governance_payload_summary()
    print('name:', payload['name'])
    print('catalog_entries:', payload['catalog_entries'])
    print('lineage_edges:', payload['lineage_edges'])
    print('datasets:', payload['datasets'])
    print('gold_datasets:', payload['gold_datasets'])
    print('bi_contract:', payload['bi_contract'])
    print('data_api_contract:', payload['data_api_contract'])
    print('openlineage:', payload['openlineage'])


if __name__ == '__main__':
    main()
