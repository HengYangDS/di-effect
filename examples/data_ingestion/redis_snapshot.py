"""A-share positions snapshot (Redis) -> JSON file PoC for the data platform DSL."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Tuple

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.files import file_sink
from di_effect_data.io_spec.redis import redis_source
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_dataeng.io_connectors.registry import register_file_io
from di_effect_dataeng.io_connectors.registry import register_redis_snapshot_io
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Config
# ============================================================================

Snapshot = Dict[str, object]

# ============================================================================
# Helpers
# ============================================================================


def _key_starts_with(key: object, prefix: str) -> bool:
    """Return key starts with."""
    if isinstance(key, bytes):
        return key.decode('utf-8').startswith(prefix)
    return str(key).startswith(prefix)


class _FakeRedis:
    def __init__(self, store: Mapping[object, Mapping[str, object]]) -> None:
        self._store = store

    def scan(
        self, cursor: int = 0, match: object = None, count: int = 1000
    ) -> Tuple[int, List[object]]:
        _ = (cursor, count)
        keys = list(self._store.keys())
        if isinstance(match, str) and match:
            prefix = match.split('*', 1)[0]
            keys = [key for key in keys if _key_starts_with(key, prefix)]
        return 0, keys

    def type(self, key: object) -> object:
        return self._store[key]['type']

    def get(self, key: object) -> object:
        return self._store[key]['value']

    def hgetall(self, key: object) -> object:
        return self._store[key]['value']

    def lrange(self, key: object, start: int, end: int) -> object:
        _ = (start, end)
        return self._store[key]['value']

    def smembers(self, key: object) -> object:
        return self._store[key]['value']

    def zrange(self, key: object, start: int, end: int, withscores: bool = False) -> object:
        _ = (start, end, withscores)
        return self._store[key]['value']


def _build_store() -> Dict[object, Mapping[str, object]]:
    """Build store."""
    return {
        b'positions:600000.SH': {'type': b'string', 'value': b'long'},
        b'positions:meta': {'type': b'hash', 'value': {b'count': b'2', b'source': b'mysql'}},
        b'ignored:1': {'type': b'string', 'value': b'skip'},
    }


def _build_io_manager(store: Mapping[object, Mapping[str, object]]) -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_redis_snapshot_io(manager, client=_FakeRedis(store))
    register_file_io(manager)
    return manager


def _build_redis_snapshot_poc(base_dir: Path) -> PipelineSpec:
    run_context = build_run_context(trade_date='2026-01-02')
    source = redis_source(
        'redis://localhost:6379/0',
        match='positions:*',
        decode=True,
    )
    sink = file_sink(path=str(base_dir / 'redis_snapshot.json'), fmt='json')

    extract = extract_step(name='extract_redis', source=source, outputs=('snapshot',))
    load = load_step(name='load_snapshot', inputs=('snapshot',), sink=sink)

    return (
        pipeline(
            'a_share_positions_redis_snapshot',
            run_context=run_context,
            require_run_context=True,
        )
        .steps(extract, load)
        .build()
    )


def _run_redis_snapshot_etl() -> Dict[str, object]:
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        store = _build_store()
        io_manager = _build_io_manager(store)
        spec = _build_redis_snapshot_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        snapshot = result.datasets['snapshot']
        sink_path = base_dir / 'redis_snapshot.json'
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'snapshot_keys': sorted(snapshot.keys()),
            'rows_out': result.results.get('load_snapshot'),
            'sink_written': sink_path.exists(),
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_redis_snapshot_payload() -> Dict[str, object]:
    payload = _run_redis_snapshot_etl()
    payload['steps'] = (
        'extract_redis',
        'load_snapshot',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_redis_snapshot_payload()
    print('name:', payload['name'])
    print('steps:', payload['steps'])
    print('edges:', payload['edges'])
    print('rows_out:', payload['rows_out'])
    print('snapshot_keys:', payload['snapshot_keys'])
    print('sink_written:', payload['sink_written'])
    print(payload['mermaid'])


if __name__ == '__main__':
    main()
