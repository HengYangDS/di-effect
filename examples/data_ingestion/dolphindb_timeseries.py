"""DolphinDB table -> memmap directory ETL PoC for low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path
from typing import Dict

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.io_spec.dolphindb import dolphindb_source
from di_effect_data.memmap.io import read_memmap_source
from di_effect_data.memmap.io import register_memmap_io
from di_effect_data.memmap.steps import memmap_sink_step
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
from di_effect_dataeng.io_connectors.registry import register_dolphindb_io
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

# ============================================================================
# Helpers
# ============================================================================


def _require_numpy():
    """Require numpy."""
    numpy = optional('numpy')
    if not optional_available(numpy):
        return None
    return numpy.require('numpy')


def _build_io_manager(reader, np) -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_dolphindb_io(manager, reader=reader)
    register_memmap_io(manager, module=np)
    return manager


@step(name='scale_factors', inputs=('factors_raw',), outputs=('factors_scaled',))
def _scale_factors(rows):
    return rows * 2.0


def _run_dolphindb_memmap_poc() -> Dict[str, object]:
    np = _require_numpy()
    if np is None:
        return {'skipped': True, 'reason': 'numpy not installed'}

    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        shape = (2, 3)
        dtype = 'float32'
        shard_rows = shape[0]
        total_rows = shard_rows * 3
        dir_path = base_dir / 'factor_memmap'
        manifest_name = 'factors.manifest.json'
        files = ('part-0000.dat', 'part-0001.dat', 'part-0002.dat')

        factors = np.arange(total_rows * shape[1], dtype=dtype).reshape((total_rows, shape[1]))

        def _read_ddb(_meta):
            return factors

        io_manager = _build_io_manager(_read_ddb, np)

        extract = extract_step(
            name='extract_ddb',
            source=dolphindb_source(
                script_path='ddb/read_factors.dos',
                target_table='factor_snapshot',
                database='dfs://warehouse',
                ddb_params={'as_of': '2026-01-02'},
            ),
            outputs=('factors_raw',),
        )
        load = memmap_sink_step(
            name='load_memmap_dir',
            path=str(dir_path),
            dtype=dtype,
            shape=shape,
            inputs=('factors_scaled',),
            layout='dir',
            shard_rows=shard_rows,
            files=files,
            manifest=manifest_name,
        )

        run_context = build_run_context(trade_date='2026-01-02')
        spec = (
            pipeline(
                'a_share_ddb_to_memmap_dir',
                run_context=run_context,
                require_run_context=True,
            )
            .steps(extract, _scale_factors, load)
            .build()
        )
        result = run_pipeline_with_io(spec, io_manager)

        source_meta = {
            'source.type': 'memmap',
            'source.path': str(dir_path),
            'memmap.dtype': dtype,
            'memmap.shape': '2,3',
            'memmap.layout': 'dir',
            'memmap.manifest': manifest_name,
        }
        loaded = read_memmap_source(source_meta, module=np)
        output_sum = 0.0
        for arr in loaded.arrays:
            output_sum += float(np.sum(arr))

        return {
            'name': spec.name,
            'rows_in': int(factors.shape[0]),
            'rows_out': result.results.get('load_memmap_dir'),
            'shape': shape,
            'dtype': dtype,
            'layout': 'dir',
            'dir_path': str(dir_path),
            'manifest_path': str(dir_path / manifest_name),
            'files': tuple(loaded.files),
            'input_sum': float(np.sum(factors)),
            'output_sum': output_sum,
            'manifest': dict(loaded.manifest),
            'mermaid': export_mermaid(spec),
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_dolphindb_memmap_payload() -> Dict[str, object]:
    payload = _run_dolphindb_memmap_poc()
    if payload.get('skipped'):
        return payload
    payload['steps'] = (
        'extract_ddb',
        'scale_factors',
        'load_memmap_dir',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_dolphindb_memmap_payload()
    print('payload:', payload)


if __name__ == '__main__':
    main()
