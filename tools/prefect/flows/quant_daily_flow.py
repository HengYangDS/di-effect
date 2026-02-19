# ruff: noqa: I001
"""Prefect flow compiled from the quant daily pipeline spec."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Sequence
from typing import Tuple

# ============================================================================
# Local Imports
# ============================================================================

from prefect import flow
from prefect import get_run_logger
from prefect import task

from di_effect_data.pipeline import PipelineSpec
from examples.data_platform.e2e.quant_daily_e2e import build_quant_daily_pipeline

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_pythonpath() -> None:
    """Internal helper for bootstrap pythonpath."""
    root = Path(__file__).resolve().parents[3]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    packages_dir = root / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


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


@task(name='step')
def _step_task(step_name: str) -> str:
    """Internal helper for step task."""
    logger = get_run_logger()
    logger.info('di-effect step: %s', step_name)
    return step_name


def _build_tasks(spec: PipelineSpec) -> Mapping[str, object]:
    """Build tasks."""
    edges = spec.deterministic_edges()
    upstream_map = _build_upstream_map(edges)
    tasks: Dict[str, object] = {}
    for step_name in spec.ordered_step_names():
        task_fn = _step_task.with_options(name=step_name)
        wait_for: Sequence[object] = [
            tasks[item] for item in upstream_map.get(step_name, ()) if item in tasks
        ]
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


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    quant_daily_flow()

# ============================================================================
# Module State
# ============================================================================

_BOOTSTRAP = _bootstrap_pythonpath()
