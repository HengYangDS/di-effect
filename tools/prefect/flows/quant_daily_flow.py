"""Prefect flow that compiles a fine-grained DAG from PipelineSpec."""

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Sequence
from typing import Tuple

from prefect import flow
from prefect import task

from di_effect_data.pipeline import PipelineSpec
from examples.data_platform.quant_daily_e2e import build_quant_daily_pipeline


def _build_upstream_map(edges: Iterable[Tuple[str, str]]) -> Dict[str, Tuple[str, ...]]:
    upstream: Dict[str, set] = {}
    for source, target in edges:
        upstream.setdefault(target, set()).add(source)
        upstream.setdefault(source, set())
    ordered = {}
    for key, values in upstream.items():
        ordered[key] = tuple(sorted(values))
    return ordered


@task(name='step')
def _step_task(step_name: str) -> str:
    return step_name


def _build_tasks(spec: PipelineSpec) -> Mapping[str, object]:
    edges = spec.deterministic_edges()
    upstream_map = _build_upstream_map(edges)
    tasks: Dict[str, object] = {}
    for step_name in spec.ordered_step_names():
        task_fn = _step_task.with_options(name=step_name)
        wait_for: Sequence[object] = [tasks[item] for item in upstream_map.get(step_name, ()) if item in tasks]
        if wait_for:
            tasks[step_name] = task_fn(step_name, wait_for=list(wait_for))
        else:
            tasks[step_name] = task_fn(step_name)
    return tasks


@flow(name='a_share_daily_e2e_skeleton')
def quant_daily_flow(trade_date: str = '2026-01-02') -> Mapping[str, object]:
    spec = build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date=trade_date,
    )
    _build_tasks(spec)
    return {'steps': list(spec.ordered_step_names())}


if __name__ == '__main__':
    quant_daily_flow()
