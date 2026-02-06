"""Dagster repository for di-effect data platform demos."""

import os
import sys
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

from di_effect_data.pipeline import PipelineSpec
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


def quant_daily_skeleton_job():
    spec = build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date='2026-01-02',
    )
    graph = _job_from_spec(spec)
    return graph.to_job(name='a_share_daily_factor_skeleton')


defs = Definitions(
    jobs=[
        quant_daily_skeleton_job(),
    ]
)
