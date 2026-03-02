"""Runner for the memmap storage example."""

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
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline.plan import export_mermaid
from examples.data_ingestion._memmap_storage.constants import INPUT_FILENAME
from examples.data_ingestion._memmap_storage.constants import MEMMAP_DTYPE
from examples.data_ingestion._memmap_storage.constants import MEMMAP_SHAPE
from examples.data_ingestion._memmap_storage.constants import OUTPUT_FILENAME
from examples.data_ingestion._memmap_storage.io import _build_io_manager
from examples.data_ingestion._memmap_storage.pipeline import build_memmap_poc

# ============================================================================
# Config
# ============================================================================

NUMPY = optional('numpy')

# ============================================================================
# Public API
# ============================================================================


def _run_memmap_poc() -> Dict[str, object]:
    """Run memmap poc."""
    np = _require_numpy()
    if np is None:
        return {
            'skipped': True,
            'reason': 'numpy not installed',
        }

    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        input_path = base_dir / INPUT_FILENAME
        output_path = base_dir / OUTPUT_FILENAME

        original = _build_input_memmap(input_path, MEMMAP_SHAPE, MEMMAP_DTYPE, np)
        io_manager = _build_io_manager(np)

        spec = build_memmap_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)

        output_array = _load_output_memmap(output_path, MEMMAP_SHAPE, MEMMAP_DTYPE, np)

        rows_in = int(result.datasets['raw'].shape[0])
        rows_out = result.results.get('load_memmap')
        return {
            'name': spec.name,
            'rows_in': rows_in,
            'rows_out': rows_out,
            'shape': MEMMAP_SHAPE,
            'dtype': MEMMAP_DTYPE,
            'input_sum': float(np.sum(original)),
            'output_sum': float(np.sum(output_array)),
            'output_path': str(output_path),
            'mermaid': export_mermaid(spec),
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_memmap_payload() -> Dict[str, object]:
    """Build memmap payload."""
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
# Helpers
# ============================================================================


def _require_numpy():
    """Require numpy."""
    if not optional_available(NUMPY):
        return None
    return NUMPY.require('numpy')


def _build_input_memmap(path: Path, shape: Tuple[int, int], dtype: str, np) -> object:
    """Build input memmap."""
    data = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)
    mapped = np.memmap(str(path), mode='w+', dtype=dtype, shape=shape, order='C')
    mapped[:] = data
    mapped.flush()
    return data


def _load_output_memmap(path: Path, shape: Tuple[int, int], dtype: str, np) -> object:
    """Load output memmap into a dense array."""
    output_map = np.memmap(str(path), mode='r', dtype=dtype, shape=shape, order='C')
    return np.asarray(output_map)
