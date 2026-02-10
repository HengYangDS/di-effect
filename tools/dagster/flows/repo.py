"""Dagster repository for di-effect data platform demos."""

import json
import os
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Sequence
from typing import Tuple


def _bootstrap_pythonpath() -> None:
    root = os.getenv('DI_EFFECT_REPO')
    if root:
        root_path = Path(root).resolve()
    else:
        root_path = Path(__file__).resolve().parents[3]
    if str(root_path) not in sys.path:
        sys.path.insert(0, str(root_path))
    packages_dir = root_path / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


_bootstrap_pythonpath()

from dagster import DependencyDefinition
from dagster import Definitions
from dagster import GraphDefinition
from dagster import In
from dagster import Nothing
from dagster import Out
from dagster import op

from di_effect_data.data_map import build_data_map_snapshot
from di_effect_data.pipeline import PipelineSpec
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step
from examples.data_platform.e2e.quant_daily_e2e import build_quant_daily_pipeline


def _build_upstream_map(edges: Iterable[Tuple[str, str]]) -> Dict[str, Tuple[str, ...]]:
    upstream: Dict[str, set] = {}
    for source, target in edges:
        upstream.setdefault(target, set()).add(source)
        upstream.setdefault(source, set())
    ordered = {}
    for key, values in upstream.items():
        ordered[key] = tuple(sorted(values))
    return ordered


def _build_step_op(step_name: str, upstreams: Sequence[str]):
    ins = {upstream: In(Nothing) for upstream in upstreams}

    @op(name=step_name, ins=ins, out=Out(Nothing))
    def _step_op(**_kwargs) -> None:
        return None

    return _step_op


def _job_from_spec(spec: PipelineSpec) -> GraphDefinition:
    edges = spec.deterministic_edges()
    upstream_map = _build_upstream_map(edges)
    step_names = spec.ordered_step_names()
    ops = {}
    for step_name in step_names:
        ops[step_name] = _build_step_op(step_name, upstream_map.get(step_name, ()))

    dependencies: Dict[str, Mapping[str, DependencyDefinition]] = {}
    for target, upstreams in upstream_map.items():
        if not upstreams:
            continue
        dependencies[target] = {upstream: DependencyDefinition(upstream) for upstream in upstreams}

    return GraphDefinition(
        name='a_share_daily_factor_graph',
        node_defs=[ops[name] for name in step_names],
        dependencies=dependencies,
    )


def _write_data_map_snapshot(path: Path, payload: Mapping[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def _apply_health_template(snapshot: Mapping[str, object], dataset_id: str) -> None:
    datasets = snapshot.get('datasets')
    if not isinstance(datasets, list):
        return
    for dataset in datasets:
        if not isinstance(dataset, dict):
            continue
        if dataset.get('id') != dataset_id:
            continue
        dataset.update(
            {
                'health_score': 92,
                'health_status': 'green',
                'health_components': {
                    'latency': 0.96,
                    'freshness': 0.94,
                    'quality': 1.0,
                    'backlog': 0.88,
                    'coverage': 0.98,
                },
                'hot_e2e_latency_p99_ms': 3800,
                'minute_publish_delay_p99_ms': 4200,
                'patch_backlog_rows': 12000,
                'backlog_limit_rows': 100000,
                'freshness_sla_s': 5,
                'last_degradation_step': 'watermark_increase',
                'last_backfill_window': '2026-02-10T03:00:00Z/2026-02-10T03:10:00Z',
            }
        )
        return


def quant_daily_skeleton_job():
    spec = build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date='2026-01-02',
    )
    graph = _job_from_spec(spec)
    return graph.to_job(name='a_share_daily_factor_skeleton')


@step(
    name='ingest_tick_events',
    outputs=('ds://ods/market/tick_ods',),
    metadata={
        'source.type': 'kafka',
        'source.params': {
            'bootstrap_servers': 'kafka:9092',
            'topics': ['market_ticks'],
            'max_messages': 10000,
            'timeout_s': 1.0,
            'value.format': 'json',
        },
        'checkpoint.store.type': 'redis',
        'checkpoint.store.uri': 'redis://redis:6379/0',
        'checkpoint.key': 'market_ticks:offset',
        'resource.queue': 'hot_path',
    },
)
def ingest_tick_events() -> None:
    return None


@step(
    name='minute_base_v0',
    inputs=('ds://ods/market/tick_ods',),
    outputs=('ds://market/minute_base',),
    metadata={
        'sink.type': 'dolphindb',
        'sink.database': 'dfs://market_hot',
        'sink.table': 'minute_base',
        'sink.mode': 'append',
        'resource.queue': 'hot_path',
    },
)
def minute_base_v0() -> None:
    return None


@step(
    name='minute_patch',
    inputs=('ds://market/minute_base',),
    outputs=('ds://market/minute_patch',),
    metadata={
        'sink.type': 'dolphindb',
        'sink.database': 'dfs://market_hot',
        'sink.table': 'minute_patch',
        'sink.mode': 'append',
        'resource.queue': 'hot_path',
    },
)
def minute_patch() -> None:
    return None


@step(
    name='hot_sla_monitor',
    inputs=('ds://market/minute_base',),
    outputs=('ds://obs/hot_path_metrics',),
    metadata={
        'sink.type': 'metrics',
        'resource.queue': 'hot_path',
    },
)
def hot_sla_monitor() -> None:
    return None


@step(
    name='hot_health_score',
    inputs=('ds://obs/hot_path_metrics',),
    outputs=('ds://obs/hot_path_health',),
    metadata={
        'resource.queue': 'hot_path',
    },
)
def hot_health_score() -> None:
    return None


@step(
    name='data_map_snapshot',
    inputs=('ds://obs/hot_path_health',),
    outputs=('ds://catalog/data_map_snapshot',),
    metadata={
        'sink.type': 'file',
        'sink.path': 'var/tools/data_map/data_map.json',
        'sink.format': 'json',
        'resource.queue': 'hot_path',
    },
)
def data_map_snapshot() -> None:
    spec = build_hot_path_pipeline()
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    _apply_health_template(snapshot, 'ds://market/minute_rt')
    _write_data_map_snapshot(Path('var/tools/data_map/data_map.json'), snapshot)
    return None


def build_hot_path_pipeline() -> PipelineSpec:
    return (
        pipeline(
            'hot_path_l1_skeleton',
            metadata={
                'trigger.type': 'event',
                'trigger.source': 'kafka',
                'trigger.event': 'topic://market_ticks',
                'obs.freshness_sla_s': 5,
                'catalog.name': 'market_hot_path',
                'catalog.owner': 'data-platform',
                'catalog.tier': 'gold',
                'ownership.team': 'platform',
                'dataset.id': 'ds://market/minute_rt',
                'release.version': '2026.1',
            },
        )
        .steps(
            ingest_tick_events,
            minute_base_v0,
            minute_patch,
            hot_sla_monitor,
            hot_health_score,
            data_map_snapshot,
        )
        .connect(ingest_tick_events, minute_base_v0)
        .connect(minute_base_v0, minute_patch)
        .connect(minute_base_v0, hot_sla_monitor)
        .connect(hot_sla_monitor, hot_health_score)
        .connect(hot_health_score, data_map_snapshot)
        .build()
    )


def hot_path_skeleton_job():
    spec = build_hot_path_pipeline()
    graph = _job_from_spec(spec)
    return graph.to_job(name='hot_path_l1_skeleton')


defs = Definitions(
    jobs=[
        quant_daily_skeleton_job(),
        hot_path_skeleton_job(),
    ]
)
