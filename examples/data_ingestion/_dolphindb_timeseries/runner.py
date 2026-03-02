"""Runner for the DolphinDB memmap example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path
from typing import Dict

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.memmap.io import read_memmap_source
from di_effect_data.pipeline.plan import export_mermaid
from examples.data_ingestion._dolphindb_timeseries.constants import MANIFEST_NAME
from examples.data_ingestion._dolphindb_timeseries.constants import MEMMAP_DIRNAME
from examples.data_ingestion._dolphindb_timeseries.constants import MEMMAP_DTYPE
from examples.data_ingestion._dolphindb_timeseries.constants import MEMMAP_FILES
from examples.data_ingestion._dolphindb_timeseries.constants import MEMMAP_SHAPE
from examples.data_ingestion._dolphindb_timeseries.io import _build_io_manager
from examples.data_ingestion._dolphindb_timeseries.pipeline import build_dolphindb_memmap_poc

# ============================================================================
# Config
# ============================================================================

NUMPY = optional('numpy')

# ============================================================================
# Public API
# ============================================================================


def _run_dolphindb_memmap_poc() -> Dict[str, object]:
    """Run dolphindb memmap poc."""
    np = _require_numpy()
    if np is None:
        return {'skipped': True, 'reason': 'numpy not installed'}

    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        shard_rows = MEMMAP_SHAPE[0]
        total_rows = shard_rows * len(MEMMAP_FILES)
        dir_path = base_dir / MEMMAP_DIRNAME
        factors = np.arange(total_rows * MEMMAP_SHAPE[1], dtype=MEMMAP_DTYPE).reshape(
            (total_rows, MEMMAP_SHAPE[1])
        )

        def _read_ddb(_meta):
            return factors

        io_manager = _build_io_manager(_read_ddb, np)
        spec = build_dolphindb_memmap_poc(base_dir)
        result = run_pipeline_with_io(spec, io_manager)

        loaded = read_memmap_source(_build_source_meta(dir_path), module=np)
        output_sum = _sum_memmap(loaded, np)

        return {
            'name': spec.name,
            'rows_in': int(factors.shape[0]),
            'rows_out': result.results.get('load_memmap_dir'),
            'shape': MEMMAP_SHAPE,
            'dtype': MEMMAP_DTYPE,
            'layout': 'dir',
            'dir_path': str(dir_path),
            'manifest_path': str(dir_path / MANIFEST_NAME),
            'files': tuple(loaded.files),
            'input_sum': float(np.sum(factors)),
            'output_sum': output_sum,
            'manifest': dict(loaded.manifest),
            'mermaid': export_mermaid(spec),
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_dolphindb_memmap_payload() -> Dict[str, object]:
    """Build dolphindb memmap payload."""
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
# Helpers
# ============================================================================


def _require_numpy():
    """Require numpy."""
    if not optional_available(NUMPY):
        return None
    return NUMPY.require('numpy')


def _build_source_meta(dir_path: Path) -> Dict[str, object]:
    """Build memmap source metadata."""
    return {
        'source.type': 'memmap',
        'source.path': str(dir_path),
        'memmap.dtype': MEMMAP_DTYPE,
        'memmap.shape': f'{MEMMAP_SHAPE[0]},{MEMMAP_SHAPE[1]}',
        'memmap.layout': 'dir',
        'memmap.manifest': MANIFEST_NAME,
    }


def _sum_memmap(loaded, np) -> float:
    """Sum arrays from memmap source."""
    total = 0.0
    for arr in loaded.arrays:
        total += float(np.sum(arr))
    return total
