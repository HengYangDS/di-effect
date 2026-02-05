"""Prefect flow compiled from the quant daily pipeline spec."""

import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Sequence
from typing import Tuple


def _bootstrap_pythonpath() -> None:
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    packages_dir = root / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


_bootstrap_pythonpath()

from prefect import flow  # noqa: E402
from prefect import get_run_logger  # noqa: E402
from prefect import task  # noqa: E402
from examples.data_platform.quant_daily_e2e import build_quant_daily_pipeline  # noqa: E402


def _build_upstream_map(edges: Iterable[Tuple[str, str]]) -> Dict[str, Tuple[str, ...]]:
    upstream: Dict[str, set] = {}
    for source, target in edges:
        upstream.setdefault(target, set()).add(source)
        upstream.setdefault(source, set())
    ordered: Dict[str, Tuple[str, ...]] = {}
    for key, values in upstream.items():
        ordered[key] = tuple(sorted(values))
    return ordered


@task
def _prefect_step(step_name: str, *upstream: Sequence[object]) -> str:
    _ = upstream
    logger = get_run_logger()
    logger.info('di-effect step: %s', step_name)
    return step_name


@flow(name='a_share_daily_e2e_prefect')
def quant_daily_flow(trade_date: str = '2026-01-02') -> Dict[str, object]:
    spec = build_quant_daily_pipeline(
        checkpoint_path=Path('snapshot_checkpoint.json'),
        trade_date=trade_date,
    )
    upstream_map = _build_upstream_map(spec.deterministic_edges())
    futures: Dict[str, object] = {}
    for step_name in spec.ordered_step_names():
        deps = [futures[name] for name in upstream_map.get(step_name, ())]
        futures[step_name] = _prefect_step.submit(step_name, *deps)
    return futures


if __name__ == '__main__':
    quant_daily_flow()
