"""Dagster repository for di-effect data platform demos."""

# ============================================================================
# Imports
# ============================================================================

import sys
from datetime import datetime
from datetime import timezone
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Sequence
from typing import Tuple

from dagster import Definitions
from dagster import DependencyDefinition
from dagster import GraphDefinition
from dagster import In
from dagster import Nothing
from dagster import Out
from dagster import op

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_data.pipeline import PipelineSpec

# ============================================================================
# Local Imports
# ============================================================================

from di_effect_stdlib.config.env import get_env
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths

try:
    from di_effect_compat.cache import cache
except ImportError:
    cache = lru_cache(maxsize=None)

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_pythonpath() -> None:
    """Bootstrap pythonpath."""
    root = get_env('DI_EFFECT_REPO', default=None)
    root_path = Path(root).resolve() if root else Path(__file__).resolve().parents[3]
    if str(root_path) not in sys.path:
        sys.path.insert(0, str(root_path))
    packages_dir = root_path / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


@cache
def _load_pipeline_components() -> Dict[str, object]:
    """Load pipeline components with optional path bootstrapping."""

    def _import_components() -> Dict[str, object]:
        from di_effect_data.data_map import build_data_map_snapshot
        from di_effect_data.pipeline import PipelineSpec
        from di_effect_data.pipeline import pipeline
        from di_effect_data.pipeline import step
        from examples.quant_scenarios._daily_factor_pipeline.pipeline import (
            _build_quant_daily_pipeline,
        )
        from examples.solutions.data_platform._shared._health_snapshot_utils import (
            apply_health_template,
        )
        from examples.solutions.data_platform._shared._health_snapshot_utils import (
            write_data_map_snapshot,
        )

        return {
            'PipelineSpec': PipelineSpec,
            'apply_health_template': apply_health_template,
            'build_data_map_snapshot': build_data_map_snapshot,
            'pipeline': pipeline,
            'step': step,
            'write_data_map_snapshot': write_data_map_snapshot,
            '_build_quant_daily_pipeline': _build_quant_daily_pipeline,
        }

    try:
        return _import_components()
    except ModuleNotFoundError:
        _bootstrap_pythonpath()
        return _import_components()


def _build_upstream_map(edges: Iterable[Tuple[str, str]]) -> Dict[str, Tuple[str, ...]]:
    """Build upstream map."""
    upstream: Dict[str, set] = {}
    for source, target in edges:
        upstream.setdefault(target, set()).add(source)
        upstream.setdefault(source, set())
    ordered = {}
    for key, values in upstream.items():
        ordered[key] = tuple(sorted(values))
    return ordered


def _build_step_op(step_name: str, upstreams: Sequence[str]):
    """Build step op."""
    ins = {upstream: In(Nothing) for upstream in upstreams}

    @op(name=step_name, ins=ins, out=Out(Nothing))
    def _step_op(**_kwargs) -> None:
        return None

    return _step_op


def _job_from_spec(spec: 'PipelineSpec') -> GraphDefinition:
    """Build job from spec."""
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


def _quant_daily_skeleton_job():
    """Quant daily skeleton job."""
    components = _load_pipeline_components()
    build_quant_daily_pipeline = components['_build_quant_daily_pipeline']
    spec = build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date='2026-01-02',
    )
    graph = _job_from_spec(spec)
    return graph.to_job(name='a_share_daily_factor_skeleton')


def _build_hot_path_steps():
    """Build hot path steps."""
    components = _load_pipeline_components()
    step = components['step']
    build_data_map_snapshot = components['build_data_map_snapshot']
    apply_health_template = components['apply_health_template']
    write_data_map_snapshot = components['write_data_map_snapshot']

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
    def _ingest_tick_events() -> None:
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
    def _minute_base_v0() -> None:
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
    def _minute_patch() -> None:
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
    def _hot_sla_monitor() -> None:
        return None

    @step(
        name='hot_health_score',
        inputs=('ds://obs/hot_path_metrics',),
        outputs=('ds://obs/hot_path_health',),
        metadata={
            'resource.queue': 'hot_path',
        },
    )
    def _hot_health_score() -> None:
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
    def _data_map_snapshot() -> None:
        spec = _build_hot_path_pipeline()
        snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
        apply_health_template(snapshot, 'ds://market/minute_rt')
        write_data_map_snapshot(Path('var/tools/data_map/data_map.json'), snapshot)

    return (
        _ingest_tick_events,
        _minute_base_v0,
        _minute_patch,
        _hot_sla_monitor,
        _hot_health_score,
        _data_map_snapshot,
    )


def _build_hot_path_pipeline() -> 'PipelineSpec':
    """Build hot path pipeline."""
    components = _load_pipeline_components()
    pipeline = components['pipeline']
    (
        _ingest_tick_events,
        _minute_base_v0,
        _minute_patch,
        _hot_sla_monitor,
        _hot_health_score,
        _data_map_snapshot,
    ) = _build_hot_path_steps()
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
            _ingest_tick_events,
            _minute_base_v0,
            _minute_patch,
            _hot_sla_monitor,
            _hot_health_score,
            _data_map_snapshot,
        )
        .connect(_ingest_tick_events, _minute_base_v0)
        .connect(_minute_base_v0, _minute_patch)
        .connect(_minute_base_v0, _hot_sla_monitor)
        .connect(_hot_sla_monitor, _hot_health_score)
        .connect(_hot_health_score, _data_map_snapshot)
        .build()
    )


def _hot_path_skeleton_job():
    """Hot path skeleton job."""
    spec = _build_hot_path_pipeline()
    graph = _job_from_spec(spec)
    return graph.to_job(name='hot_path_l1_skeleton')


# ============================================================================
# Definitions
# ============================================================================

defs = Definitions(
    jobs=[
        _quant_daily_skeleton_job(),
        _hot_path_skeleton_job(),
    ]
)
