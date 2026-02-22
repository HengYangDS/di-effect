"""A-share factor memmap ETL PoC for low-code pipelines."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path
from typing import Dict
from typing import Tuple

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.memmap.io import register_memmap_io
from di_effect_data.memmap.steps import memmap_sink_step
from di_effect_data.memmap.steps import memmap_source_step
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step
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


def _build_input_memmap(path: Path, shape: Tuple[int, int], dtype: str, np) -> object:
    """Build input memmap."""
    data = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)
    mapped = np.memmap(str(path), mode='w+', dtype=dtype, shape=shape, order='C')
    mapped[:] = data
    mapped.flush()
    return data


@step(name='scale_array', inputs=('raw',), outputs=('scaled',))
def _scale_array(data):
    return data * 2.0


def _build_io_manager(np) -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_memmap_io(manager, module=np)
    return manager


def _run_memmap_poc() -> Dict[str, object]:
    np = _require_numpy()
    if np is None:
        return {
            'skipped': True,
            'reason': 'numpy not installed',
        }

    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        shape = (4, 3)
        dtype = 'float32'
        input_path = base_dir / 'input.dat'
        output_path = base_dir / 'output.dat'

        original = _build_input_memmap(input_path, shape, dtype, np)
        io_manager = _build_io_manager(np)

        extract = memmap_source_step(
            name='extract_memmap',
            path=str(input_path),
            dtype=dtype,
            shape=shape,
            outputs=('raw',),
        )
        load = memmap_sink_step(
            name='load_memmap',
            path=str(output_path),
            dtype=dtype,
            shape=shape,
            inputs=('scaled',),
        )

        run_context = build_run_context(trade_date='2026-01-02')
        spec = (
            pipeline(
                'a_share_factor_memmap',
                run_context=run_context,
                require_run_context=True,
            )
            .steps(extract, _scale_array, load)
            .build()
        )
        result = run_pipeline_with_io(spec, io_manager)

        output_map = np.memmap(str(output_path), mode='r', dtype=dtype, shape=shape, order='C')
        output_array = np.asarray(output_map)

        rows_in = int(result.datasets['raw'].shape[0])
        rows_out = result.results.get('load_memmap')
        return {
            'name': spec.name,
            'rows_in': rows_in,
            'rows_out': rows_out,
            'shape': shape,
            'dtype': dtype,
            'input_sum': float(np.sum(original)),
            'output_sum': float(np.sum(output_array)),
            'output_path': str(output_path),
            'mermaid': export_mermaid(spec),
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_memmap_payload() -> Dict[str, object]:
    payload = _run_memmap_poc()
    if payload.get('skipped'):
        return payload
    payload['steps'] = (
        'extract_memmap',
        'scale_array',
        'load_memmap',
    )
    return payload


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _build_memmap_payload()
    print('payload:', payload)


if __name__ == '__main__':
    main()
